from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime
from uuid import uuid4

from utils.exceptions import DataPenggunaTidakValidError


class Pengguna:
    POLA_USERNAME = re.compile(r"^[a-z0-9_]{3,20}$")
    PANJANG_MIN_PASSWORD = 6
    # jumlah iterasi PBKDF2, cukup lambat untuk menahan tebakan massal
    ITERASI_HASH = 120_000

    def __init__(
        self,
        username: str,
        nama_lengkap: str,
        password_hash: str,
        salt: str,
        user_id: str | None = None,
        dibuat_pada: datetime | None = None,
    ) -> None:
        self.__username = self.validasi_username(username)
        self.__nama_lengkap = self._validasi_nama(nama_lengkap)
        if not password_hash or not salt:
            raise DataPenggunaTidakValidError("Hash password dan salt wajib diisi.")
        self.__password_hash = password_hash
        self.__salt = salt
        self.__user_id = user_id.strip() if user_id else uuid4().hex[:10]
        self.__dibuat_pada = dibuat_pada or datetime.now().replace(microsecond=0)

    @classmethod
    def buat_baru(cls, username: str, nama_lengkap: str, password: str) -> Pengguna:
        cls.validasi_password(password)
        salt = secrets.token_hex(16)
        return cls(
            username=username,
            nama_lengkap=nama_lengkap,
            password_hash=cls.hash_password(password, salt),
            salt=salt,
        )

    @classmethod
    def hash_password(cls, password: str, salt: str) -> str:
        hasil = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), cls.ITERASI_HASH
        )
        return hasil.hex()

    @classmethod
    def validasi_username(cls, username: str) -> str:
        if not isinstance(username, str):
            raise DataPenggunaTidakValidError("Username harus berupa teks.")
        nilai = username.strip().lower()
        if not cls.POLA_USERNAME.match(nilai):
            raise DataPenggunaTidakValidError(
                "Username 3-20 karakter, hanya huruf, angka, dan garis bawah (_)."
            )
        return nilai

    @classmethod
    def validasi_password(cls, password: str) -> None:
        if not isinstance(password, str) or len(password) < cls.PANJANG_MIN_PASSWORD:
            raise DataPenggunaTidakValidError(
                f"Password minimal {cls.PANJANG_MIN_PASSWORD} karakter."
            )

    @staticmethod
    def _validasi_nama(nama: str) -> str:
        if not isinstance(nama, str) or not nama.strip():
            raise DataPenggunaTidakValidError("Nama lengkap tidak boleh kosong.")
        return " ".join(nama.split())

    def cocokkan_password(self, password: str) -> bool:
        if not isinstance(password, str):
            return False
        hash_masuk = self.hash_password(password, self.__salt)
        return hmac.compare_digest(hash_masuk, self.__password_hash)

    @property
    def user_id(self) -> str:
        return self.__user_id

    @property
    def username(self) -> str:
        return self.__username

    @property
    def nama_lengkap(self) -> str:
        return self.__nama_lengkap

    @property
    def nama_panggilan(self) -> str:
        return self.__nama_lengkap.split()[0]

    @property
    def password_hash(self) -> str:
        return self.__password_hash

    @property
    def salt(self) -> str:
        return self.__salt

    @property
    def dibuat_pada(self) -> datetime:
        return self.__dibuat_pada

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Pengguna):
            return NotImplemented
        return self.__user_id == other.__user_id

    def __hash__(self) -> int:
        return hash(self.__user_id)

    def __repr__(self) -> str:
        return f"Pengguna(user_id={self.__user_id!r}, username={self.__username!r})"

    def __str__(self) -> str:
        return f"{self.__nama_lengkap} (@{self.__username})"
