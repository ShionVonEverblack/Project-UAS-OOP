from __future__ import annotations

from models import Pengguna
from storage.repository import Repository
from storage.seed import isi_data_awal_jika_kosong
from utils.exceptions import AutentikasiGagalError, DataPenggunaTidakValidError
from utils.file_handler import catat_log_aktivitas


class AuthService:
    def __init__(self, repository: Repository) -> None:
        if not isinstance(repository, Repository):
            raise TypeError("AuthService membutuhkan objek Repository.")
        self.__repository = repository
        self.__pengguna_aktif: Pengguna | None = None

    @property
    def pengguna_aktif(self) -> Pengguna | None:
        return self.__pengguna_aktif

    @property
    def sudah_masuk(self) -> bool:
        return self.__pengguna_aktif is not None

    def daftar(
        self,
        username: str,
        nama_lengkap: str,
        password: str,
        konfirmasi_password: str,
    ) -> Pengguna:
        if password != konfirmasi_password:
            raise DataPenggunaTidakValidError("Konfirmasi password tidak sama.")
        pengguna = Pengguna.buat_baru(username, nama_lengkap, password)
        self.__repository.simpan_pengguna(pengguna)
        # akun baru langsung dibekali deck contoh agar menu tidak kosong
        isi_data_awal_jika_kosong(self.__repository.untuk_pengguna(pengguna))
        catat_log_aktivitas(f"Akun baru terdaftar: @{pengguna.username}.")
        return pengguna

    def masuk(self, username: str, password: str) -> Pengguna:
        pengguna = self.__repository.cari_pengguna(username or "")
        # pesan sama untuk username salah atau password salah
        if pengguna is None or not pengguna.cocokkan_password(password):
            raise AutentikasiGagalError()
        self.__pengguna_aktif = pengguna
        catat_log_aktivitas(f"@{pengguna.username} masuk.")
        return pengguna

    def keluar(self) -> None:
        if self.__pengguna_aktif is not None:
            catat_log_aktivitas(f"@{self.__pengguna_aktif.username} keluar.")
        self.__pengguna_aktif = None

    def repository_pengguna(self) -> Repository:
        if self.__pengguna_aktif is None:
            raise AutentikasiGagalError()
        return self.__repository.untuk_pengguna(self.__pengguna_aktif)
