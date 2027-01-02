FROM apache/airflow:slim-3.4.1-python3.12

USER root
# pg_dump harus satu versi dengan server PostgreSQL-nya, age untuk mengunci cadangan
RUN . /etc/os-release \
    && install -d /usr/share/keyrings \
    && curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc -o /usr/share/keyrings/pgdg.asc \
    && echo "deb [signed-by=/usr/share/keyrings/pgdg.asc] https://apt.postgresql.org/pub/repos/apt ${VERSION_CODENAME}-pgdg main" > /etc/apt/sources.list.d/pgdg.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends postgresql-client-19 age libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && install -d -o airflow -g root /opt/rumah

# image Airflow membawa pg_dump versi lama, jadi yang 19 harus ditemukan lebih dulu
ENV PATH=/usr/lib/postgresql/19/bin:$PATH
RUN case "$(pg_dump --version)" in *' 19.'*) ;; *) exit 1 ;; esac

USER airflow
RUN pip install --no-cache-dir \
      "apache-airflow==3.4.1" \
      apache-airflow-providers-fab \
      apache-airflow-providers-postgres \
      authlib \
      --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.12.txt

# dbt, klien Spark, dan pelatih modelnya dipisah dari Airflow, supaya versi pustakanya tidak saling mengunci
COPY airflow/butuh-dbt.txt airflow/butuh-spark.txt airflow/butuh-ml.txt /opt/rumah/
RUN python -m venv /opt/rumah/dbt && /opt/rumah/dbt/bin/pip install --no-cache-dir -r /opt/rumah/butuh-dbt.txt \
    && python -m venv /opt/rumah/spark && /opt/rumah/spark/bin/pip install --no-cache-dir -r /opt/rumah/butuh-spark.txt \
    && python -m venv /opt/rumah/ml && /opt/rumah/ml/bin/pip install --no-cache-dir -r /opt/rumah/butuh-ml.txt

COPY airflow/webserver_config.py /opt/airflow/webserver_config.py
