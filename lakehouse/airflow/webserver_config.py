"""
Login Airflow lewat Keycloak. Airflow tidak menyimpan kata sandi siapa pun,
ia cuma menerjemahkan peran dari Keycloak menjadi peran Airflow.

author: Rizky Alfaridzy
"""

import os

from flask_appbuilder.const import AUTH_OAUTH

ALAMAT = os.environ["ALAMAT"]
LUAR = f"{ALAMAT}/masuk/realms/rumah/protocol/openid-connect"
DALAM = "http://keycloak:8080/masuk/realms/rumah/protocol/openid-connect"

AUTH_TYPE = AUTH_OAUTH
AUTH_USER_REGISTRATION = True
AUTH_USER_REGISTRATION_ROLE = "Public"
AUTH_ROLES_SYNC_AT_LOGIN = True
AUTH_ROLES_MAPPING = {
    "admin-data": ["Admin"],
    "analis": ["Viewer"],
}
OAUTH_PROVIDERS = [
    {
        "name": "keycloak",
        "icon": "fa-key",
        "token_key": "access_token",
        "remote_app": {
            "client_id": "airflow",
            "client_secret": os.environ["KLIEN_AIRFLOW"],
            "api_base_url": "http://keycloak:8080/masuk/realms/rumah/protocol/",
            "authorize_url": f"{LUAR}/auth",
            "access_token_url": f"{DALAM}/token",
            "jwks_uri": f"{DALAM}/certs",
            "client_kwargs": {"scope": "openid email profile"},
        },
    }
]
