FROM flink:2.2.2-java17
USER root
ADD --chmod=644 --checksum=sha256:f3db8802b23523d6dbc2142ac6c6a5fecdc99881b24d5e1db82256aa32568b6e \
    https://repo1.maven.org/maven2/org/apache/flink/flink-sql-connector-kafka/5.1.0-2.2/flink-sql-connector-kafka-5.1.0-2.2.jar /opt/flink/lib/
ADD --chmod=644 --checksum=sha256:c79bbee8792b1115c321e4be99fab3fb36db0bf8fa2bba24b481e6da14416de3 \
    https://repo1.maven.org/maven2/org/apache/iceberg/iceberg-flink-runtime-2.2/1.12.0/iceberg-flink-runtime-2.2-1.12.0.jar /opt/flink/lib/
ADD --chmod=644 --checksum=sha256:6443332781f26a7199009d9517cd1eb013fbf54ca1c9759a2a9e487542b1d52a \
    https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-client-api/3.4.3/hadoop-client-api-3.4.3.jar /opt/flink/lib/
ADD --chmod=644 --checksum=sha256:bd20267b0555766ae84697dd888f074ca326d8e2ec3c0008928a6ac2966c67de \
    https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-client-runtime/3.4.3/hadoop-client-runtime-3.4.3.jar /opt/flink/lib/
# nomor pengguna disamakan dengan pemilik folder NAS
RUN chown -R 1000:1000 /opt/flink/bin /opt/flink/conf /opt/flink/log /opt/flink/plugins \
    && chmod -R a+rX /opt/flink \
    && install -d -o 1000 -g 1000 /checkpoint /kerja
COPY --chown=1000:1000 pembayaran.sql kirim.sh /kerja/
USER 1000:1000
