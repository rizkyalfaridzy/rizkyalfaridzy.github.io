"""
Mengambil berkas baru dari NAS, memeriksanya, lalu memasukkannya ke Iceberg.

author: Rizky Alfaridzy
"""

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Asset

WIB = pendulum.timezone("Asia/Jakarta")
RAK_MENTAH = Asset("rumah://perunggu/berkas")

with DAG(
    dag_id="impor_nas",
    description="Berkas di NAS masuk ke Iceberg setelah cocok dengan lembar kontrolnya",
    doc_md=__doc__,
    schedule="*/10 * * * *",
    start_date=pendulum.datetime(2027, 1, 1, tz=WIB),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(seconds=30), "execution_timeout": timedelta(minutes=20)},
    tags=["masuk", "spark"],
):
    BashOperator(
        task_id="muat_dan_periksa",
        bash_command="/opt/rumah/spark/bin/python /opt/airflow/kerja/impor_nas.py",
        outlets=[RAK_MENTAH],
    )
