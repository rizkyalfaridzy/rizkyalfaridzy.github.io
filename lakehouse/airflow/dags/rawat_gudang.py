"""
Merapikan tabel Iceberg: berkas kecil digabung, versi lama dibuang.
Flink menulis berkas baru tiap sepuluh detik. Kalau tidak pernah dirapikan,
bertanya ke tabelnya makin lama makin lambat.

author: Rizky Alfaridzy
"""

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from airflow.timetables.trigger import CronTriggerTimetable

WIB = pendulum.timezone("Asia/Jakarta")

with DAG(
    dag_id="rawat_gudang",
    description="Menggabungkan berkas kecil dan membuang versi lama",
    doc_md=__doc__,
    schedule=CronTriggerTimetable("40 * * * *", timezone=WIB),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=2), "execution_timeout": timedelta(minutes=30)},
    tags=["perawatan", "spark"],
):
    BashOperator(
        task_id="rapikan",
        bash_command="/opt/rumah/spark/bin/python /opt/airflow/kerja/rawat_gudang.py",
    )
