"""
Cadangan tiap malam: database para alat dan isi lakehouse, lalu salinannya dikunci
untuk disimpan di tempat yang tidak tersambung jaringan.
Seminggu sekali cadangannya dipulihkan ke tempat kosong dan angkanya dicocokkan.

author: Rizky Alfaridzy
"""

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

WIB = pendulum.timezone("Asia/Jakarta")
BIASA = {"retries": 2, "retry_delay": timedelta(minutes=3), "execution_timeout": timedelta(hours=1)}

with DAG(
    dag_id="cadangan",
    description="Menyalin database dan lakehouse, lalu mengunci salinannya",
    doc_md=__doc__,
    schedule="15 1 * * *",
    start_date=pendulum.datetime(2027, 1, 1, tz=WIB),
    catchup=False,
    max_active_runs=1,
    default_args=BIASA,
    tags=["cadangan"],
):
    salin = BashOperator(task_id="salin_ke_nas", bash_command="/opt/airflow/cadangan/salin.sh ")
    kunci = BashOperator(task_id="kunci_untuk_offline", bash_command="/opt/airflow/cadangan/kunci_offline.sh ")
    salin >> kunci

with DAG(
    dag_id="uji_pulih",
    description="Memulihkan cadangan terakhir ke database kosong dan mencocokkan isinya",
    doc_md=__doc__,
    schedule="0 3 * * 0",
    start_date=pendulum.datetime(2027, 1, 1, tz=WIB),
    catchup=False,
    max_active_runs=1,
    default_args=BIASA,
    tags=["cadangan"],
):
    BashOperator(task_id="pulihkan_dan_cocokkan", bash_command="/opt/airflow/cadangan/uji_pulih.sh ")
