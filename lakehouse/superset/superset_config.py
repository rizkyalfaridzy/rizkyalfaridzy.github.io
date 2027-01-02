"""
Setelan Superset: login lewat Keycloak, simpanan sementara di Redis,
dan pintu MCP supaya asisten AI bisa bertanya dengan hak akses orang yang login.

author: Rizky Alfaridzy
"""

import os

from flask_appbuilder.security.manager import AUTH_OAUTH

ALAMAT = os.environ["ALAMAT"]
KEYCLOAK = os.environ.get("KEYCLOAK", "http://keycloak:8080/masuk")
REDIS = os.environ.get("REDIS", "redis://redis:6379")
REALM = "realms/rumah/protocol"

SECRET_KEY = os.environ["KUNCI_SUPERSET"]
SQLALCHEMY_DATABASE_URI = os.environ["DATABASE_SUPERSET"]
SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 1800}

# di belakang Nginx, jadi alamat aslinya dibaca dari header
ENABLE_PROXY_FIX = True
PROXY_FIX_CONFIG = {"x_for": 1, "x_proto": 1, "x_host": 1, "x_port": 0, "x_prefix": 0}
SESSION_COOKIE_NAME = "superset"
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
TALISMAN_ENABLED = False  # header pengamannya sudah dipasang Nginx

# ---------------------------------------------------------------- siapa boleh apa
AUTH_TYPE = AUTH_OAUTH
AUTH_USER_REGISTRATION = True
AUTH_USER_REGISTRATION_ROLE = "Public"
AUTH_ROLES_SYNC_AT_LOGIN = True
AUTH_ROLES_MAPPING = {
    "admin-data": ["Admin"],
    "analis": ["Gamma", "sql_lab", "Analis"],
    "teller": ["Gamma", "Cabang Bandung"],
}
OAUTH_PROVIDERS = [
    {
        "name": "keycloak",
        "icon": "fa-key",
        "token_key": "access_token",
        "remote_app": {
            "client_id": "superset",
            "client_secret": os.environ["KLIEN_SUPERSET"],
            "api_base_url": f"{KEYCLOAK}/{REALM}/",
            "authorize_url": f"{ALAMAT}/masuk/{REALM}/openid-connect/auth",
            "access_token_url": f"{KEYCLOAK}/{REALM}/openid-connect/token",
            "jwks_uri": f"{KEYCLOAK}/{REALM}/openid-connect/certs",
            "client_kwargs": {"scope": "openid email profile"},
        },
    }
]

# ---------------------------------------------------------------- jawaban yang barusan disimpan di Redis
def _simpanan(awalan: str, detik: int) -> dict:
    return {
        "CACHE_TYPE": "RedisCache",
        "CACHE_DEFAULT_TIMEOUT": detik,
        "CACHE_KEY_PREFIX": f"superset_{awalan}_",
        "CACHE_REDIS_URL": f"{REDIS}/1",
    }


CACHE_CONFIG = _simpanan("umum", 300)
DATA_CACHE_CONFIG = _simpanan("data", 300)
FILTER_STATE_CACHE_CONFIG = _simpanan("saringan", 86400)
EXPLORE_FORM_DATA_CACHE_CONFIG = _simpanan("jelajah", 86400)
RATELIMIT_STORAGE_URI = f"{REDIS}/2"

# ---------------------------------------------------------------- tampilan
APP_NAME = "Rumah data"
D3_FORMAT = {"decimal": ",", "thousands": ".", "grouping": [3], "currency": ["Rp", ""]}
D3_TIME_FORMAT = {
    "dateTime": "%-d %b %Y, %H:%M", "date": "%-d %b %Y", "time": "%H:%M:%S", "periods": ["AM", "PM"],
    "days": ["Minggu", "Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"],
    "shortDays": ["Min", "Sen", "Sel", "Rab", "Kam", "Jum", "Sab"],
    "months": ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"],
    "shortMonths": ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"],
}
CURRENCIES = ["IDR"]
DEFAULT_TIME_FILTER = "No filter"
ROW_LIMIT = 5000
SUPERSET_WEBSERVER_TIMEOUT = 60
FEATURE_FLAGS = {"DASHBOARD_RBAC": True, "TAGGING_SYSTEM": False, "ALERT_REPORTS": False}
EXTRA_CATEGORICAL_COLOR_SCHEMES = [
    {
        "id": "rumah",
        "label": "Rumah data",
        "isDefault": True,
        "colors": ["#2b62b0", "#d97a1f", "#5b3f8c", "#138a8a", "#b5396a", "#6f7687", "#8a5a12", "#3f7fd6"],
    },
]
EXTRA_SEQUENTIAL_COLOR_SCHEMES = []
THEME_DEFAULT = {
    "token": {
        "brandAppName": "Rumah data",
        "brandLogoAlt": "Rumah data",
        "brandLogoUrl": f"{ALAMAT}/ikon.svg",
        "brandLogoHref": f"{ALAMAT}/",
        "brandLogoHeight": "30px",
        "brandLogoMargin": "10px 0",
        "colorPrimary": "#2b62b0",
        "colorLink": "#2b62b0",
        "borderRadius": 4,
        "fontFamily": "Inter, system-ui, sans-serif",
    },
    # tombol "semua" dan "kebalikannya" di sebelah legenda tidak dipakai
    "echartsOptionsOverrides": {"legend": {"selector": False}},
}
THEME_DARK = {**THEME_DEFAULT, "algorithm": "dark"}
ENABLE_UI_THEME_ADMINISTRATION = False

# ---------------------------------------------------------------- pintu untuk asisten AI
MCP_SERVICE_HOST = "0.0.0.0"
MCP_SERVICE_PORT = 5008
MCP_AUTH_ENABLED = True
MCP_RBAC_ENABLED = True
MCP_JWT_ALGORITHM = "RS256"
MCP_JWKS_URI = f"{KEYCLOAK}/{REALM}/openid-connect/certs"
MCP_JWT_ISSUER = f"{ALAMAT}/masuk/realms/rumah"
MCP_JWT_AUDIENCE = "loket-api"
# Batas bawaannya dibuat untuk model yang membaca datanya mentah-mentah. Di sini yang membaca
# dan menghitung itu Python, modelnya cuma menerima belasan kalimat, jadi tabelnya boleh utuh.
MCP_RESPONSE_SIZE_CONFIG = {"enabled": True, "token_limit": 250_000, "warn_threshold_pct": 80, "excluded_tools": []}
