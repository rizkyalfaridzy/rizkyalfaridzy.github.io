"""
Belajar lagi tiap Minggu dini hari: uang tunai bank, kartu yang dicuri, dan panen sawit.

Tiap model diuji dulu di masa lalu, lalu dibandingkan dengan tebakan sederhana dan dengan versi yang sedang dipakai.
Yang kalah dicatat di MLflow, tapi tidak dipasang. Untuk melihat penjaganya bekerja, jalankan dengan
**data_diacak** dinyalakan: modelnya pasti jelek, dan dashboard harus tetap memakai versi lama.

author: Rizky Alfaridzy
"""

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param
from airflow.timetables.trigger import CronTriggerTimetable

WIB = pendulum.timezone("Asia/Jakarta")

with DAG(
    dag_id="belajar",
    description="Melatih tiga model dan memasang yang lebih baik",
    doc_md=__doc__,
    schedule=CronTriggerTimetable("0 2 * * 0", timezone=WIB),
    start_date=pendulum.datetime(2027, 1, 1, tz=WIB),
    catchup=False,
    max_active_runs=1,
    # satu per satu, supaya memorinya tidak berebut dengan alat lain
    max_active_tasks=1,
    # dinyalakan oleh ./jalan.sh belajar, sesudah MLflow-nya hidup
    is_paused_upon_creation=True,
    params={"data_diacak": Param(False, type="boolean", description="Sengaja membuat model yang jelek")},
    default_args={"retries": 1, "retry_delay": timedelta(seconds=20), "execution_timeout": timedelta(minutes=15)},
    tags=["model"],
):
    for kode, nama in {"tunai": "uang_tunai_bank", "janggal": "kartu_dicuri", "sawit": "panen_sawit"}.items():
        BashOperator(
            task_id=nama,
            bash_command="/opt/rumah/ml/bin/python /opt/airflow/kerja/belajar.py " + kode + "{{ ' jelek' if params.data_diacak else '' }}",
        )
