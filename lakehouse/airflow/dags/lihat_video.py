"""
Membaca video yang masuk ke NAS hari ini: drone di kebun sawit, dan kamera antrean di kantor cabang.

Yang ditulis ke Iceberg cuma letak, detik, dan nama videonya. Jadi tabelnya kecil dan bisa digabung dengan data lain,
sedangkan videonya sendiri tetap di NAS dan bisa dibuka lagi dari tiap baris.

author: Rizky Alfaridzy
"""

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from airflow.timetables.trigger import CronTriggerTimetable

WIB = pendulum.timezone("Asia/Jakarta")

with DAG(
    dag_id="lihat_video",
    description="Menghitung pohon dan antrean dari video di NAS",
    doc_md=__doc__,
    schedule=CronTriggerTimetable("30 16 * * *", timezone=WIB),
    catchup=False,
    max_active_runs=1,
    # satu per satu, supaya memorinya tidak berebut dengan alat lain
    max_active_tasks=1,
    # dinyalakan oleh ./jalan.sh video
    is_paused_upon_creation=True,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=20), "execution_timeout": timedelta(minutes=15)},
    tags=["model", "video"],
):
    for apa, nama in {"kebun": "hitung_pohon", "antrean": "hitung_antrean"}.items():
        BashOperator(task_id=nama, bash_command=f"/opt/rumah/ml/bin/python /opt/airflow/kerja/lihat_video.py {apa}")
