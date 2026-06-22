from datetime import datetime, timedelta
from pathlib import Path

import pendulum
from airflow.sdk import DAG
from airflow.providers.standard.operators.empty import EmptyOperator
from cosmos import DbtTaskGroup, ProjectConfig, ProfileConfig, RenderConfig
from cosmos.constants import LoadMode
from cosmos.profiles import PostgresUserPasswordProfileMapping

POSTGRES_CONN_ID = "data_platform_postgres"
DBT_PROJECT_PATH = Path("/opt/airflow/dags/repo/examples/dbt")

DEFAULT_ARGS = {
    "owner": "data-platform",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


with DAG(
    dag_id="customer_mart_transform",
    start_date=datetime(2026, 1, 1, tzinfo=pendulum.timezone("Asia/Seoul")),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["portfolio", "dbt", "customer-mart"],
    doc_md="""
    Build LV2 customer mart after LV1 standardized source models are ready.
    This is a sanitized version of the production dbt orchestration pattern.
    """,
) as dag:
    start = EmptyOperator(task_id="start")

    dbt_models = DbtTaskGroup(
        group_id="dbt_customer_mart",
        project_config=ProjectConfig(DBT_PROJECT_PATH),
        profile_config=ProfileConfig(
            profile_name="default",
            target_name="prod",
            profile_mapping=PostgresUserPasswordProfileMapping(
                conn_id=POSTGRES_CONN_ID,
                profile_args={"schema": "lv2_customer"},
            ),
        ),
        render_config=RenderConfig(
            select=["path:models/lv2_customer"],
            load_method=LoadMode.DBT_LS,
            emit_datasets=True,
        ),
    )

    publish = EmptyOperator(task_id="publish_lv2_customer_dataset")

    start >> dbt_models >> publish
