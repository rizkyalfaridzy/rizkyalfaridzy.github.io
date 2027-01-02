"""
Pintu MCP Superset untuk asisten AI.

Superset 6.1 sudah memeriksa tanda tangan tokennya, tapi belum mencocokkannya dengan akun Superset.
Di sini pemilik tokennya dikenali dan perannya disamakan dengan Keycloak. Jadi tiap pertanyaan
asisten dijawab dengan hak akses orang yang bertanya, termasuk aturan per cabangnya.

author: Rizky Alfaridzy
"""

from fastmcp.server.dependencies import get_access_token

from superset.mcp_service import auth
from superset.mcp_service.server import run_server


def pemilik_token():
    from superset import security_manager

    token = get_access_token()
    if token is None or not token.claims.get("preferred_username"):
        raise ValueError("permintaan tanpa token yang sah")
    isi = token.claims
    orang = security_manager.auth_user_oauth({
        "username": isi["preferred_username"],
        "first_name": isi.get("given_name", isi["preferred_username"]),
        "last_name": isi.get("family_name", ""),
        "email": isi.get("email", ""),
        "role_keys": isi.get("groups", []),
    })
    if orang is None:
        raise ValueError(f"{isi['preferred_username']} tidak punya akses ke Superset")
    return auth.load_user_with_relationships(username=orang.username)


auth.get_user_from_request = pemilik_token

if __name__ == "__main__":
    run_server(host="0.0.0.0", port=5008)
