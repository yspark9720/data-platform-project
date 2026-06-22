import logging
import re
from airflow.providers.postgres.hooks.postgres import PostgresHook

log = logging.getLogger(__name__)
POSTGRES_CONN_ID = "data_platform_postgres"
IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def validate_identifier(identifier: str) -> str:
    if not IDENTIFIER_PATTERN.match(identifier):
        raise ValueError(f"Invalid SQL identifier: {identifier}")
    return identifier


def quote_identifier(identifier: str) -> str:
    return f'"{validate_identifier(identifier)}"'


def qualified_name(schema_name: str, table_name: str) -> str:
    return f"{quote_identifier(schema_name)}.{quote_identifier(table_name)}"


def ensure_daily_status_table(
    table_name: str,
    key_columns_sql: str,
    primary_key_columns: list[str],
    days_back: int = 30,
    days_forward: int = 7,
    conn_id: str = POSTGRES_CONN_ID,
) -> None:
    """Create a range-partitioned status table for idempotent daily sync jobs."""
    schema_name, base_table_name = table_name.split(".", 1)
    schema_name = validate_identifier(schema_name)
    base_table_name = validate_identifier(base_table_name)

    hook = PostgresHook(postgres_conn_id=conn_id)
    full_table = qualified_name(schema_name, base_table_name)
    pk_sql = ", ".join(primary_key_columns)

    hook.run(
        f"""
        CREATE TABLE IF NOT EXISTS {full_table} (
            {key_columns_sql},
            sync_date DATE DEFAULT CURRENT_DATE,
            sync_dtm TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY ({pk_sql}, sync_date)
        ) PARTITION BY RANGE (sync_date);
        """,
        autocommit=True,
    )

    hook.run(
        f"""
        DO $$
        DECLARE
            v_date DATE := CURRENT_DATE - INTERVAL '{days_back} days';
            v_end_date DATE := CURRENT_DATE + INTERVAL '{days_forward} days';
            v_partition_name TEXT;
        BEGIN
            WHILE v_date <= v_end_date LOOP
                v_partition_name := '{base_table_name}_' || to_char(v_date, 'YYYYMMDD');
                EXECUTE format(
                    'CREATE TABLE IF NOT EXISTS %I.%I PARTITION OF %I.%I FOR VALUES FROM (%L) TO (%L)',
                    '{schema_name}',
                    v_partition_name,
                    '{schema_name}',
                    '{base_table_name}',
                    v_date,
                    v_date + INTERVAL '1 day'
                );
                v_date := v_date + INTERVAL '1 day';
            END LOOP;
        END $$;
        """,
        autocommit=True,
    )
