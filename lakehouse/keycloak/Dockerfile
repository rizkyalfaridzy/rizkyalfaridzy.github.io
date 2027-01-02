# Keycloak dirakit dulu, jadi waktu dinyalakan tinggal jalan dan isinya tidak perlu diubah lagi.
FROM quay.io/keycloak/keycloak:26.8.4 AS rakit
ENV KC_DB=postgres KC_HEALTH_ENABLED=true KC_HTTP_RELATIVE_PATH=/masuk
COPY tema/rumah /opt/keycloak/themes/rumah
RUN /opt/keycloak/bin/kc.sh build

FROM quay.io/keycloak/keycloak:26.8.4
COPY --from=rakit /opt/keycloak/ /opt/keycloak/
COPY rumah.json /opt/keycloak/data/import/rumah.json
USER 1000
CMD ["start", "--optimized", "--import-realm"]
