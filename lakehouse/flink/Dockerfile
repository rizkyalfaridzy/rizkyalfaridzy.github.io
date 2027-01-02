FROM alpine:3.23 AS jar
COPY --from=maven ambil.sh /
RUN sh /ambil.sh /jar \
    f3db8802b23523d6dbc2142ac6c6a5fecdc99881b24d5e1db82256aa32568b6e org/apache/flink/flink-sql-connector-kafka/5.1.0-2.2/flink-sql-connector-kafka-5.1.0-2.2.jar \
    c79bbee8792b1115c321e4be99fab3fb36db0bf8fa2bba24b481e6da14416de3 org/apache/iceberg/iceberg-flink-runtime-2.2/1.12.0/iceberg-flink-runtime-2.2-1.12.0.jar \
    6443332781f26a7199009d9517cd1eb013fbf54ca1c9759a2a9e487542b1d52a org/apache/hadoop/hadoop-client-api/3.4.3/hadoop-client-api-3.4.3.jar \
    bd20267b0555766ae84697dd888f074ca326d8e2ec3c0008928a6ac2966c67de org/apache/hadoop/hadoop-client-runtime/3.4.3/hadoop-client-runtime-3.4.3.jar

FROM flink:2.2.2-java17
USER root
COPY --from=jar --chmod=644 /jar/*.jar /opt/flink/lib/
# nomor pengguna disamakan dengan pemilik folder NAS
RUN chown -R 1000:1000 /opt/flink/bin /opt/flink/conf /opt/flink/log /opt/flink/plugins \
    && chmod -R a+rX /opt/flink \
    && install -d -o 1000 -g 1000 /checkpoint /kerja
COPY --chown=1000:1000 pembayaran.sql kirim.sh /kerja/
USER 1000:1000
