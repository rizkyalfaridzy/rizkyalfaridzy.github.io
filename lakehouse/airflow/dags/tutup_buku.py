"""
Tutup buku: mengunci versi data mentah, menghitung semua laporan dengan dbt,
lalu menjalankan tesnya. Kalau satu tes saja gagal, laporan di belakangnya tidak dibuat
dan dashboard tetap menampilkan angka terakhir yang benar.

author: Rizky Alfaridzy
"""

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Asset
from airflow.timetables.assets import AssetOrTimeSchedule
from airflow.timetables.trigger import CronTriggerTimetable

WIB = pendulum.timezone("Asia/Jakarta")
RAK_MENTAH = Asset("rumah://perunggu/berkas")
LAPORAN = Asset("rumah://emas")

with DAG(
    dag_id="tutup_buku",
    description="Menghitung saldo dan laporan, lengkap dengan tesnya",
    doc_md=__doc__,
    schedule=AssetOrTimeSchedule(
        timetable=CronTriggerTimetable("*/15 * * * *", timezone=WIB), assets=[RAK_MENTAH]
    ),
    start_date=pendulum.datetime(2027, 1, 1, tz=WIB),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(seconds=20), "execution_timeout": timedelta(minutes=15)},
    tags=["laporan", "dbt"],
):
    kunci = BashOperator(
        task_id="kunci_versi",
        bash_command="/opt/rumah/dbt/bin/python /opt/airflow/kerja/kunci_versi.py",
    )

    hitung = BashOperator(
        task_id="hitung_dan_uji",
        bash_command=(
            "cd /opt/airflow/dbt && /opt/rumah/dbt/bin/dbt build --profiles-dir . "
            "--vars '{versi: {{ ti.xcom_pull(task_ids=\"kunci_versi\") }}}'"
        ),
        env={"DBT_TARGET_PATH": "/opt/airflow/logs/dbt/target", "DBT_LOG_PATH": "/opt/airflow/logs/dbt"},
        append_env=True,
        outlets=[LAPORAN],
    )

    kunci >> hitung
