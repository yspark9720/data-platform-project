"""
Sanitized portfolio example based on a production FDW sync pattern.

Highlights:
- Wait until source relay table says all upstream tables are complete.
- Copy normal tables with CTAS for speed.
- Copy sensitive tables through Python batch processing for field-level decryption.
- Load into a temp table first, then swap only after all batches succeed.
- Track per-table sync status for idempotency and observability.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import hashlib
import logging
from typing import Any

import pendulum
from airflow.sdk import DAG
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.providers.standard.operators.python import PythonOperator, ShortCircuitOperator
from airflow.providers.standard.sensors.python import PythonSensor
from psycopg2.extras import execute_values

from utils.postgres_helper import ensure_daily_status_table, quote_identifier

log = logging.getLogger(__name__)
POSTGRES_CONN_ID = "data_platform_postgres"

SCHEMAS_TO_SYNC = ["crm", "orders", "web", "marketing"]
FETCH_BATCH_SIZE = 5_000
INSERT_PAGE_SIZE = 1_000
DEADLINE_HOUR = 3

# Business-specific table/column names are intentionally generalized.
DECRYPT_TARGETS: dict[str, dict[str, list[str]]] = {
    "crm": {
        "customer_contact": ["phone", "email"],
        "customer_contract": ["mobile_phone"],
    },
    "orders": {
        "payment_history": ["buyer_phone"],
    },
}

EXCLUDED_SYNC_TABLES: dict[str, set[str]] = {
    "web": {"archived_user_snapshot"},
}

DEFAULT_ARGS = {
    "owner": "data-platform",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


def normalize_name(name: str) -> str:
    return str(name).strip().upper()


def table_ref(schema_name: str, table_name: str) -> str:
    return f"{quote_identifier(schema_name)}.{quote_identifier(table_name)}"


def temp_table_name(table_name: str) -> str:
    digest = hashlib.md5(table_name.encode("utf-8")).hexdigest()[:8]
    safe_prefix = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in table_name)[:40]
    return f"__sync_tmp_{safe_prefix}_{digest}"


def decrypt_value(value: Any) -> Any:
    """Placeholder for a company-approved field decryption adapter."""
    if value is None or value == "":
        return value
    # In production, call a secure decryption library or service here.
    return f"decrypted({value})"


def get_decrypt_columns(schema_name: str, table_name: str) -> list[str]:
    schema_map = DECRYPT_TARGETS.get(schema_name.lower(), {})
    for configured_table, columns in schema_map.items():
        if normalize_name(configured_table) == normalize_name(table_name):
            return columns
    return []


def build_decrypt_index_map(source_columns: list[str], decrypt_columns: list[str]) -> dict[int, str]:
    source_map = {normalize_name(col): idx for idx, col in enumerate(source_columns)}
    missing = [col for col in decrypt_columns if normalize_name(col) not in source_map]
    if missing:
        raise ValueError(f"Configured decrypt columns do not exist in source table: {missing}")
    return {source_map[normalize_name(col)]: col for col in decrypt_columns}


def transform_row(row: tuple, decrypt_index_map: dict[int, str]) -> tuple:
    transformed = list(row)
    for idx, col_name in decrypt_index_map.items():
        try:
            transformed[idx] = decrypt_value(transformed[idx])
        except Exception as exc:
            # Do not log raw sensitive values.
            raise RuntimeError(f"Decryption failed: column={col_name}") from exc
    return tuple(transformed)


def get_table_columns(cursor, schema_name: str, table_name: str) -> list[str]:
    cursor.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position
        """,
        (schema_name, table_name),
    )
    columns = [row[0] for row in cursor.fetchall()]
    if not columns:
        raise ValueError(f"No columns found for {schema_name}.{table_name}")
    return columns


def mark_table_synced(cursor, schema_name: str, table_name: str, sync_date: str) -> None:
    cursor.execute(
        """
        INSERT INTO public.relay_table_sync_status(schema_name, table_name, sync_date)
        VALUES (%s, %s, %s)
        ON CONFLICT (schema_name, table_name, sync_date)
        DO UPDATE SET sync_dtm = CURRENT_TIMESTAMP
        """,
        (schema_name, table_name, sync_date),
    )


def copy_without_decrypt(hook: PostgresHook, schema_name: str, source_schema: str, target_schema: str, table_name: str, sync_date: str) -> int:
    source_table = table_ref(source_schema, table_name)
    target_table = table_ref(target_schema, table_name)

    with hook.get_conn() as conn:
        with conn.cursor() as cursor:
            cursor.execute(f"DROP TABLE IF EXISTS {target_table} CASCADE")
            cursor.execute(f"CREATE TABLE {target_table} AS SELECT * FROM {source_table}")
            cursor.execute(f"SELECT COUNT(*) FROM {target_table}")
            row_count = cursor.fetchone()[0]
            mark_table_synced(cursor, schema_name, table_name, sync_date)
            conn.commit()
            return row_count


def copy_with_decrypt(hook: PostgresHook, schema_name: str, source_schema: str, target_schema: str, table_name: str, sync_date: str, decrypt_columns: list[str]) -> int:
    read_conn = hook.get_conn()
    write_conn = hook.get_conn()
    total_rows = 0

    tmp_name = temp_table_name(table_name)
    source_table = table_ref(source_schema, table_name)
    target_table = table_ref(target_schema, table_name)
    tmp_table = table_ref(target_schema, tmp_name)

    try:
        with write_conn.cursor() as write_cursor:
            columns = get_table_columns(write_cursor, source_schema, table_name)
            decrypt_index_map = build_decrypt_index_map(columns, decrypt_columns)
            columns_sql = ", ".join(quote_identifier(col) for col in columns)

            write_cursor.execute(f"DROP TABLE IF EXISTS {tmp_table} CASCADE")
            write_cursor.execute(f"CREATE TABLE {tmp_table} AS SELECT {columns_sql} FROM {source_table} WHERE 1 = 0")
            write_conn.commit()

            insert_sql = f"INSERT INTO {tmp_table} ({columns_sql}) VALUES %s"

            read_cursor = read_conn.cursor(name=f"fdw_sync_{schema_name}_{table_name}"[:60])
            read_cursor.itersize = FETCH_BATCH_SIZE
            read_cursor.execute(f"SELECT {columns_sql} FROM {source_table}")

            while True:
                rows = read_cursor.fetchmany(FETCH_BATCH_SIZE)
                if not rows:
                    break
                transformed_rows = [transform_row(tuple(row), decrypt_index_map) for row in rows]
                execute_values(write_cursor, insert_sql, transformed_rows, page_size=INSERT_PAGE_SIZE)
                write_conn.commit()
                total_rows += len(transformed_rows)

            write_cursor.execute(f"DROP TABLE IF EXISTS {target_table} CASCADE")
            write_cursor.execute(f"ALTER TABLE {tmp_table} RENAME TO {quote_identifier(table_name)}")
            mark_table_synced(write_cursor, schema_name, table_name, sync_date)
            write_conn.commit()
            return total_rows
    except Exception:
        write_conn.rollback()
        with write_conn.cursor() as cleanup_cursor:
            cleanup_cursor.execute(f"DROP TABLE IF EXISTS {tmp_table} CASCADE")
            write_conn.commit()
        raise
    finally:
        read_conn.close()
        write_conn.close()


def ensure_management_tables() -> None:
    ensure_daily_status_table(
        table_name="public.relay_table_sync_status",
        key_columns_sql="schema_name TEXT NOT NULL, table_name TEXT NOT NULL",
        primary_key_columns=["schema_name", "table_name"],
    )


def list_expected_tables(hook: PostgresHook, source_schema: str, schema_name: str) -> list[str]:
    rows = hook.get_records(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = %s
          AND table_type = 'FOREIGN'
        ORDER BY table_name
        """,
        parameters=(source_schema,),
    )
    excluded = {normalize_name(t) for t in EXCLUDED_SYNC_TABLES.get(schema_name, set())}
    return [row[0] for row in rows if normalize_name(row[0]) not in excluded]


def check_schema_readiness(schema_name: str, **context) -> bool:
    hook = PostgresHook(postgres_conn_id=POSTGRES_CONN_ID)
    today = context["data_interval_end"].in_timezone("Asia/Seoul").strftime("%Y-%m-%d")
    source_schema = f"stg_{schema_name}"
    expected_tables = list_expected_tables(hook, source_schema, schema_name)

    if not expected_tables:
        return True

    completed = hook.get_first(
        """
        SELECT COUNT(DISTINCT table_name)
        FROM stg_public.relay_batch_manage
        WHERE schema_name = %s
          AND complete_date = %s
          AND table_name = ANY(%s)
        """,
        parameters=(schema_name, today, expected_tables),
    )[0]
    log.info("Readiness %s: %s/%s", schema_name, completed, len(expected_tables))
    return completed >= len(expected_tables)


def sync_ready_tables(schema_name: str, **context) -> bool:
    hook = PostgresHook(postgres_conn_id=POSTGRES_CONN_ID)
    today = context["data_interval_end"].in_timezone("Asia/Seoul").strftime("%Y-%m-%d")
    source_schema = f"stg_{schema_name}"
    target_schema = f"lv0_{schema_name}"
    expected_tables = list_expected_tables(hook, source_schema, schema_name)

    synced = {
        row[0]
        for row in hook.get_records(
            """
            SELECT table_name
            FROM public.relay_table_sync_status
            WHERE schema_name = %s AND sync_date = %s
            """,
            parameters=(schema_name, today),
        )
    }

    for table_name in expected_tables:
        if table_name in synced:
            continue
        decrypt_columns = get_decrypt_columns(schema_name, table_name)
        if decrypt_columns:
            row_count = copy_with_decrypt(hook, schema_name, source_schema, target_schema, table_name, today, decrypt_columns)
        else:
            row_count = copy_without_decrypt(hook, schema_name, source_schema, target_schema, table_name, today)
        log.info("Synced %s.%s rows=%s", schema_name, table_name, row_count)

    return True


with DAG(
    dag_id="daily_fdw_sync_sanitized",
    start_date=datetime(2026, 1, 1, tzinfo=pendulum.timezone("Asia/Seoul")),
    schedule="0 2 * * *",
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["portfolio", "fdw", "lv0"],
    doc_md=__doc__,
) as dag:
    init = PythonOperator(task_id="ensure_management_tables", python_callable=ensure_management_tables)

    for schema in SCHEMAS_TO_SYNC:
        wait = PythonSensor(
            task_id=f"wait_for_data_{schema}",
            python_callable=check_schema_readiness,
            op_kwargs={"schema_name": schema},
            mode="reschedule",
            poke_interval=600,
            timeout=DEADLINE_HOUR * 3600,
        )
        sync = PythonOperator(
            task_id=f"sync_ready_tables_{schema}",
            python_callable=sync_ready_tables,
            op_kwargs={"schema_name": schema},
        )
        complete = ShortCircuitOperator(task_id=f"check_complete_{schema}", python_callable=lambda x: x, op_args=[sync.output])
        signal = EmptyOperator(task_id=f"signal_completion_{schema}")

        init >> wait >> sync >> complete >> signal
