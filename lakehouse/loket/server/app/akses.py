"""
Siapa orangnya dan apa perannya. Tokennya diperiksa di sini, bukan dipercaya begitu saja
dari Nginx: tanda tangan, penerbit, tujuan, dan masa berlakunya.

author: Rizky Alfaridzy
"""

from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException

from .setelan import setelan

PERAN = {"teller", "analis", "admin-data"}
_kunci = jwt.PyJWKClient(setelan.kunci_publik, cache_keys=True, lifespan=600)


@dataclass(frozen=True)
class Orang:
    nama: str
    akun: str
    peran: frozenset[str]


def siapa(authorization: Annotated[str, Header()] = "") -> Orang:
    jenis, _, token = authorization.partition(" ")
    if jenis.lower() != "bearer" or not token:
        raise HTTPException(401, "Anda belum login.")
    try:
        isi = jwt.decode(
            token,
            _kunci.get_signing_key_from_jwt(token).key,
            algorithms=["RS256"],
            audience="loket-api",
            issuer=setelan.penerbit,
            options={"require": ["exp", "iat", "sub"]},
        )
    except jwt.PyJWTError as galat:
        raise HTTPException(401, "Login Anda sudah tidak berlaku. Coba login lagi.") from galat
    return Orang(
        nama=isi.get("name", isi["preferred_username"]),
        akun=isi["preferred_username"],
        peran=frozenset(isi.get("groups", [])) & PERAN,
    )


def boleh(*peran: str):
    """Syarat di tiap alamat: cuma peran ini yang boleh lewat."""

    def periksa(orang: Annotated[Orang, Depends(siapa)]) -> Orang:
        if not orang.peran & set(peran):
            raise HTTPException(403, "Peran Anda tidak boleh membuka halaman ini.")
        return orang

    return periksa
