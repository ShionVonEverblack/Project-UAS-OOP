"""Hierarki class Question (ABC) beserta tiga tipe soal konkret."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Protocol
from uuid import uuid4

from models.dataclasses import HasilJawaban, Rubrik
from utils.exceptions import RubrikTidakValidError, SoalTidakValidError


class GraderProtocol(Protocol):
    """Kontrak antarmuka bagi strategi Grader (diimplementasikan Anggota 2)."""

    def nilai(self, jawaban: str, rubrik: Rubrik) -> HasilJawaban:
        """Menilai jawaban esai singkat terhadap rubrik."""
        ...


class Question(ABC):
    """Abstract Base Class untuk seluruh jenis soal dalam BagBugBag."""

    def __init__(
        self,
        teks: str,
        topik: str = "Umum",
        tingkat_kesulitan: int = 1,
        id_soal: str | None = None,
    ) -> None:
        if not isinstance(teks, str) or not teks.strip():
            raise SoalTidakValidError("Teks pertanyaan tidak boleh kosong.")
        if not isinstance(topik, str) or not topik.strip():
            raise SoalTidakValidError("Topik pertanyaan tidak boleh kosong.")

        self.__id_soal = id_soal.strip() if id_soal else uuid4().hex[:8]
        self.__teks = teks.strip()
        self.__topik = topik.strip()
        self.__tingkat_kesulitan = 1
        self.tingkat_kesulitan = tingkat_kesulitan  # Validasi via setter

    @property
    def id_soal(self) -> str:
        """Mengembalikan ID unik soal."""
        return self.__id_soal

    @property
    def teks(self) -> str:
        """Mengembalikan isi teks pertanyaan."""
        return self.__teks

    @property
    def topik(self) -> str:
        """Mengembalikan topik/materi kuliah soal."""
        return self.__topik

    @property
    def tingkat_kesulitan(self) -> int:
        """Mengembalikan tingkat kesulitan soal (skala 1-5)."""
        return self.__tingkat_kesulitan

    @tingkat_kesulitan.setter
    def tingkat_kesulitan(self, nilai: int) -> None:
        if isinstance(nilai, bool) or not isinstance(nilai, int) or not 1 <= nilai <= 5:
            raise SoalTidakValidError("Tingkat kesulitan harus bilangan bulat 1-5.")
        self.__tingkat_kesulitan = nilai

    @abstractmethod
    def periksa(
        self,
        jawaban: str,
        grader: GraderProtocol | None = None,
    ) -> HasilJawaban:
        """Memeriksa jawaban pengguna dan mengembalikan HasilJawaban."""

    @abstractmethod
    def tipe(self) -> str:
        """Mengembalikan penanda string tipe soal."""

    @abstractmethod
    def to_dict(self) -> dict[str, object]:
        """Mengubah objek soal menjadi dictionary untuk penyimpanan SQLite/JSON."""

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> Question:
        """Factory classmethod untuk membangun kembali subclass Question dari dict."""
        tipe_soal = str(data.get("tipe", "")).lower()
        umum = {
            "teks": str(data.get("teks", "")),
            "topik": str(data.get("topik", "Umum")),
            "tingkat_kesulitan": int(data.get("tingkat_kesulitan", 1)),
            "id_soal": str(data["id_soal"]) if data.get("id_soal") else None,
        }

        if tipe_soal == "multiple_choice":
            opsi_raw = data.get("opsi")
            if not isinstance(opsi_raw, Mapping):
                raise SoalTidakValidError("Data opsi Pilihan Ganda harus berupa dict.")
            return MultipleChoice(
                opsi={str(k): str(v) for k, v in opsi_raw.items()},
                kunci_jawaban=str(data.get("kunci_jawaban", "")),
                **umum,
            )

        if tipe_soal == "true_false":
            kunci_raw = data.get("kunci_jawaban")
            if not isinstance(kunci_raw, bool):
                raise SoalTidakValidError("Kunci jawaban TrueFalse harus bertipe bool.")
            return TrueFalse(kunci_jawaban=kunci_raw, **umum)

        if tipe_soal == "short_essay":
            rubrik_raw = data.get("rubrik")
            if not isinstance(rubrik_raw, dict):
                raise RubrikTidakValidError("Data rubrik ShortEssay harus berupa dict.")
            return ShortEssay(rubrik=Rubrik.from_dict(rubrik_raw), **umum)

        raise SoalTidakValidError(f"Tipe soal tidak dikenal: '{tipe_soal}'.")

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(id_soal={self.__id_soal!r}, "
            f"topik={self.__topik!r}, tingkat_kesulitan={self.__tingkat_kesulitan})"
        )

    def __str__(self) -> str:
        return f"[{self.tipe().upper()}] ({self.__topik}) {self.__teks}"


class MultipleChoice(Question):
    """Soal Pilihan Ganda dengan opsi berlabel (mis. A, B, C, D)."""

    def __init__(
        self,
        teks: str,
        opsi: Mapping[str, str],
        kunci_jawaban: str,
        topik: str = "Umum",
        tingkat_kesulitan: int = 1,
        id_soal: str | None = None,
    ) -> None:
        super().__init__(teks, topik, tingkat_kesulitan, id_soal)

        if not isinstance(opsi, Mapping) or len(opsi) < 2:
            raise SoalTidakValidError("Soal Pilihan Ganda minimal memiliki 2 opsi.")

        opsi_bersih = {
            str(k).strip().upper(): str(v).strip()
            for k, v in opsi.items()
            if str(k).strip() and str(v).strip()
        }
        if len(opsi_bersih) < 2:
            raise SoalTidakValidError("Setiap label dan teks opsi tidak boleh kosong.")

        kunci_norm = kunci_jawaban.strip().upper()
        if kunci_norm not in opsi_bersih:
            raise SoalTidakValidError(
                f"Kunci jawaban '{kunci_norm}' tidak ada dalam daftar opsi."
            )

        self.__opsi: dict[str, str] = opsi_bersih
        self.__kunci_jawaban: str = kunci_norm

    @property
    def opsi(self) -> dict[str, str]:
        """Mengembalikan salinan dictionary opsi agar internal state aman."""
        return dict(self.__opsi)

    @property
    def kunci_jawaban(self) -> str:
        """Mengembalikan label kunci jawaban benar (read-only)."""
        return self.__kunci_jawaban

    def tipe(self) -> str:
        return "multiple_choice"

    def periksa(
        self,
        jawaban: str,
        grader: GraderProtocol | None = None,
    ) -> HasilJawaban:
        del grader  # Tidak dibutuhkan untuk soal pilihan ganda
        if not isinstance(jawaban, str) or not jawaban.strip():
            raise SoalTidakValidError("Jawaban Pilihan Ganda tidak boleh kosong.")

        pilihan = jawaban.strip().upper()
        if pilihan not in self.__opsi:
            raise SoalTidakValidError(
                f"Pilihan '{pilihan}' tidak valid. Pilih salah satu dari {list(self.__opsi)}."
            )

        if pilihan == self.__kunci_jawaban:
            return HasilJawaban(
                benar=True,
                skor=100.0,
                kualitas_saran=5,
                umpan_balik=f"Benar! Jawaban yang tepat adalah {self.__kunci_jawaban}.",
            )

        return HasilJawaban(
            benar=False,
            skor=0.0,
            kualitas_saran=1,
            umpan_balik=(
                f"Kurang tepat. Jawaban benar adalah {self.__kunci_jawaban}: "
                f"{self.__opsi[self.__kunci_jawaban]}."
            ),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id_soal": self.id_soal,
            "tipe": self.tipe(),
            "teks": self.teks,
            "topik": self.topik,
            "tingkat_kesulitan": self.tingkat_kesulitan,
            "opsi": self.opsi,
            "kunci_jawaban": self.__kunci_jawaban,
        }


class TrueFalse(Question):
    """Soal Benar/Salah."""

    _TOKEN_BENAR: frozenset[str] = frozenset({"true", "benar", "t", "b", "ya", "1"})
    _TOKEN_SALAH: frozenset[str] = frozenset({"false", "salah", "f", "s", "tidak", "0"})

    def __init__(
        self,
        teks: str,
        kunci_jawaban: bool,
        topik: str = "Umum",
        tingkat_kesulitan: int = 1,
        id_soal: str | None = None,
    ) -> None:
        super().__init__(teks, topik, tingkat_kesulitan, id_soal)
        if not isinstance(kunci_jawaban, bool):
            raise SoalTidakValidError("Kunci jawaban TrueFalse harus berupa boolean.")
        self.__kunci_jawaban = kunci_jawaban

    @property
    def kunci_jawaban(self) -> bool:
        """Mengembalikan nilai kebenaran soal (read-only)."""
        return self.__kunci_jawaban

    def tipe(self) -> str:
        return "true_false"

    def periksa(
        self,
        jawaban: str,
        grader: GraderProtocol | None = None,
    ) -> HasilJawaban:
        del grader
        if isinstance(jawaban, bool):
            nilai_user = jawaban
        elif isinstance(jawaban, str):
            token = jawaban.strip().lower()
            if token in self._TOKEN_BENAR:
                nilai_user = True
            elif token in self._TOKEN_SALAH:
                nilai_user = False
            else:
                raise SoalTidakValidError(
                    "Jawaban Benar/Salah harus berupa 'Benar'/'Salah' atau 'True'/'False'."
                )
        else:
            raise SoalTidakValidError("Format jawaban Benar/Salah tidak valid.")

        label_kunci = "Benar" if self.__kunci_jawaban else "Salah"
        if nilai_user is self.__kunci_jawaban:
            return HasilJawaban(
                benar=True,
                skor=100.0,
                kualitas_saran=5,
                umpan_balik=f"Benar! Pernyataan tersebut bernilai {label_kunci}.",
            )

        return HasilJawaban(
            benar=False,
            skor=0.0,
            kualitas_saran=1,
            umpan_balik=f"Kurang tepat. Pernyataan tersebut seharusnya bernilai {label_kunci}.",
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id_soal": self.id_soal,
            "tipe": self.tipe(),
            "teks": self.teks,
            "topik": self.topik,
            "tingkat_kesulitan": self.tingkat_kesulitan,
            "kunci_jawaban": self.__kunci_jawaban,
        }


class ShortEssay(Question):
    """Soal Esai Singkat yang memiliki Rubrik (Composition) dan mendukung Grader polimorfik."""

    def __init__(
        self,
        teks: str,
        rubrik: Rubrik,
        topik: str = "Umum",
        tingkat_kesulitan: int = 2,
        id_soal: str | None = None,
    ) -> None:
        super().__init__(teks, topik, tingkat_kesulitan, id_soal)
        if not isinstance(rubrik, Rubrik):
            raise RubrikTidakValidError("ShortEssay wajib menerima objek Rubrik yang valid.")
        self.__rubrik = rubrik

    @property
    def rubrik(self) -> Rubrik:
        """Mengembalikan Rubrik penilaian soal (immutable)."""
        return self.__rubrik

    def tipe(self) -> str:
        return "short_essay"

    def periksa(
        self,
        jawaban: str,
        grader: GraderProtocol | None = None,
    ) -> HasilJawaban:
        if not isinstance(jawaban, str) or not jawaban.strip():
            raise SoalTidakValidError("Jawaban esai tidak boleh kosong.")

        # Delegasi polimorfik ke strategi Grader (Anggota 2) bila disediakan
        if grader is not None:
            return grader.nilai(jawaban, self.__rubrik)

        # Fallback mandiri berbasis pencocokan kata kunci rubrik (tanpa dependensi eksternal)
        teks_norm = jawaban.lower()
        tercakup: list[str] = []
        hilang: list[str] = []
        bobot_diperoleh = 0.0

        for item in self.__rubrik.kata_kunci:
            if item.kata.lower() in teks_norm:
                tercakup.append(item.kata)
                bobot_diperoleh += item.bobot
            else:
                hilang.append(item.kata)

        skor = (bobot_diperoleh / self.__rubrik.total_bobot) * 100.0
        kualitas = self._petakan_skor_ke_kualitas(skor)
        umpan_balik = (
            "Semua konsep utama sudah tercakup."
            if not hilang
            else f"Konsep yang belum disebut: {', '.join(hilang)}."
        )
        return HasilJawaban(
            benar=skor >= 60.0,
            skor=skor,
            kualitas_saran=kualitas,
            konsep_tercakup=tuple(tercakup),
            konsep_hilang=tuple(hilang),
            umpan_balik=umpan_balik,
        )

    @staticmethod
    def _petakan_skor_ke_kualitas(skor: float) -> int:
        """Memetakan skor 0-100 ke skala kualitas SM-2 (0-5)."""
        if skor >= 90.0:
            return 5
        if skor >= 75.0:
            return 4
        if skor >= 60.0:
            return 3
        if skor >= 40.0:
            return 2
        if skor >= 20.0:
            return 1
        return 0

    def to_dict(self) -> dict[str, object]:
        return {
            "id_soal": self.id_soal,
            "tipe": self.tipe(),
            "teks": self.teks,
            "topik": self.topik,
            "tingkat_kesulitan": self.tingkat_kesulitan,
            "rubrik": self.__rubrik.to_dict(),
        }
