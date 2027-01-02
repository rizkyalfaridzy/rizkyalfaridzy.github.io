FROM spark:4.1.4-java21-python3
USER root
ADD --chmod=644 --checksum=sha256:3123c3798af642dd537230923548e013ef41cc28b6626e5225808cf5670a0f82 \
    https://repo1.maven.org/maven2/org/apache/iceberg/iceberg-spark-runtime-4.1_2.13/1.12.0/iceberg-spark-runtime-4.1_2.13-1.12.0.jar /opt/spark/jars/
COPY spark-defaults.conf /opt/spark/conf/spark-defaults.conf
# nomor pengguna disamakan dengan pemilik folder NAS
RUN useradd --uid 1000 --create-home --home-dir /home/pekerja pekerja \
    && install -d -o pekerja -g pekerja /opt/spark/logs /catatan \
    && chown pekerja:pekerja /opt/spark/work-dir
USER pekerja
ENV SPARK_NO_DAEMONIZE=1
EXPOSE 15002 4040
ENTRYPOINT ["/opt/spark/sbin/start-connect-server.sh"]
