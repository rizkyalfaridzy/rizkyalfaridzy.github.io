FROM alpine:3.23 AS jar
COPY --from=maven ambil.sh /
RUN sh /ambil.sh /jar \
    9776fca62dfc84f312d5c1aff9791f6f3cf56d518a8eca4a3a8dca7a95ef8881 org/postgresql/postgresql/42.7.15/postgresql-42.7.15.jar

# Katalog REST bawaan proyek Iceberg, ditambah driver PostgreSQL
# supaya catatan versi tabelnya disimpan di database, bukan di memori.
FROM apache/iceberg-rest-fixture:1.10.1
COPY --from=jar --chmod=644 /jar/postgresql-42.7.15.jar /usr/lib/iceberg-rest/postgresql.jar
USER iceberg
CMD ["java", "-Xms96m", "-Xmx256m", "-cp", "iceberg-rest-adapter.jar:postgresql.jar", "org.apache.iceberg.rest.RESTCatalogServer"]
