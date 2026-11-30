"""Implementasi konkret strategi penilai esai: Keyword, TF-IDF, dan Combined."""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence

from grader.base import Grader
from models.dataclasses import HasilJawaban, Rubrik
from utils.exceptions import RubrikTidakValidError, SoalTidakValidError

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    _SKLEARN_TERSEDIA = True
except ImportError:
    _SKLEARN_TERSEDIA = False


def _validasi_jawaban_esai(jawaban: str) -> str:
    """Pastikan jawaban esai berupa string non-kosong."""
    if not isinstance(jawaban, str) or not jawaban.strip():
        raise SoalTidakValidError("Jawaban esai tidak boleh kosong.")
    return jawaban.strip()


class KeywordGrader(Grader):
    """Nilai esai berdasarkan kecocokan kata kunci berbobot pada rubrik."""

    def __init__(self, ambang_lulus: float = 60.0) -> None:
        if not 0.0 <= ambang_lulus <= 100.0:
            raise ValueError("ambang_lulus harus berada di rentang 0-100.")
        self.__ambang_lulus = float(ambang_lulus)

    @property
    def ambang_lulus(self) -> float:
        return self.__ambang_lulus

    def nilai(self, jawaban: str, rubrik: Rubrik) -> HasilJawaban:
        if not isinstance(rubrik, Rubrik):
            raise RubrikTidakValidError("Parameter rubrik harus bertipe Rubrik.")

        teks_norm = _validasi_jawaban_esai(jawaban).lower()
        tercakup: list[str] = []
        hilang: list[str] = []
        bobot_diperoleh = 0.0

        for item in rubrik.kata_kunci:
            if item.kata.lower() in teks_norm:
                tercakup.append(item.kata)
                bobot_diperoleh += item.bobot
            else:
                hilang.append(item.kata)

        skor = round((bobot_diperoleh / rubrik.total_bobot) * 100.0, 2)
        kualitas = self.petakan_skor_ke_kualitas(skor)
        umpan_balik = (
            "Seluruh konsep kunci dalam rubrik sudah disebutkan."
            if not hilang
            else f"Konsep yang belum tercakup: {', '.join(hilang)}."
        )

        return HasilJawaban(
            benar=skor >= self.__ambang_lulus,
            skor=skor,
            kualitas_saran=kualitas,
            konsep_tercakup=tuple(tercakup),
            konsep_hilang=tuple(hilang),
            umpan_balik=umpan_balik,
        )


class TfidfGrader(Grader):
    """Nilai kemiripan teks jawaban dengan acuan memakai TF-IDF + cosine similarity.

    Menggunakan scikit-learn bila tersedia, dengan implementasi TF-IDF Python
    sebagai fallback.
    """

    _POLA_TOKEN = re.compile(r"[a-z0-9]+")

    def __init__(
        self,
        korpus_dek: Sequence[str] | None = None,
        *,
        gunakan_sklearn: bool = True,
        ambang_lulus: float = 60.0,
    ) -> None:
        if not 0.0 <= ambang_lulus <= 100.0:
            raise ValueError("ambang_lulus harus berada di rentang 0-100.")
        self.__korpus_dek = (
            tuple(teks.strip() for teks in korpus_dek if isinstance(teks, str) and teks.strip())
            if korpus_dek is not None
            else ()
        )
        self.__gunakan_sklearn = bool(gunakan_sklearn and _SKLEARN_TERSEDIA)
        self.__ambang_lulus = float(ambang_lulus)

    @property
    def mode_mesin(self) -> str:
        """Tunjukkan mesin evaluasi yang digunakan."""
        return "scikit-learn" if self.__gunakan_sklearn else "fallback-manual"

    def hitung_kemiripan(self, jawaban: str, acuan: str) -> float:
        """Hitung cosine similarity dalam rentang 0.0 hingga 1.0."""
        dokumen = [jawaban, acuan, *self.__korpus_dek]
        if self.__gunakan_sklearn:
            return self._kemiripan_sklearn(dokumen)
        return self._kemiripan_manual(dokumen)

    @staticmethod
    def _kemiripan_sklearn(dokumen: list[str]) -> float:
        try:
            vektorizer = TfidfVectorizer(lowercase=True)
            matriks = vektorizer.fit_transform(dokumen)
        except ValueError as error:
            if "empty vocabulary" not in str(error).lower():
                raise
            return 0.0
        nilai_cos = float(cosine_similarity(matriks[0], matriks[1])[0][0])
        return max(0.0, min(1.0, nilai_cos))

    @classmethod
    def _kemiripan_manual(cls, dokumen: list[str]) -> float:
        """Implementasi TF-IDF + cosine similarity murni Python (smooth IDF)."""
        tokenized = [cls._POLA_TOKEN.findall(teks.lower()) for teks in dokumen]
        if not tokenized[0] or not tokenized[1]:
            return 0.0

        n_docs = len(tokenized)
        df: Counter[str] = Counter()
        for tokens in tokenized:
            df.update(set(tokens))

        def bangun_vektor(tokens: list[str]) -> dict[str, float]:
            tf = Counter(tokens)
            return {
                kata: jumlah * (math.log((1.0 + n_docs) / (1.0 + df[kata])) + 1.0)
                for kata, jumlah in tf.items()
            }

        vec_jawaban = bangun_vektor(tokenized[0])
        vec_acuan = bangun_vektor(tokenized[1])
        dot = sum(
            bobot * vec_acuan.get(kata, 0.0) for kata, bobot in vec_jawaban.items()
        )
        norm_jawaban = math.sqrt(sum(nilai * nilai for nilai in vec_jawaban.values()))
        norm_acuan = math.sqrt(sum(nilai * nilai for nilai in vec_acuan.values()))
        if norm_jawaban == 0.0 or norm_acuan == 0.0:
            return 0.0
        return max(0.0, min(1.0, dot / (norm_jawaban * norm_acuan)))

    def nilai(self, jawaban: str, rubrik: Rubrik) -> HasilJawaban:
        if not isinstance(rubrik, Rubrik):
            raise RubrikTidakValidError("Parameter rubrik harus bertipe Rubrik.")

        teks_bersih = _validasi_jawaban_esai(jawaban)
        kemiripan = self.hitung_kemiripan(teks_bersih, rubrik.jawaban_acuan)
        skor = round(kemiripan * 100.0, 2)
        kualitas = self.petakan_skor_ke_kualitas(skor)

        return HasilJawaban(
            benar=skor >= self.__ambang_lulus,
            skor=skor,
            kualitas_saran=kualitas,
            umpan_balik=(
                f"Kemiripan teks TF-IDF ({self.mode_mesin}) sebesar {skor:.1f}% "
                "terhadap jawaban acuan."
            ),
        )


class CombinedGrader(Grader):
    """Gabungkan skor kata kunci rubrik dan kemiripan teks TF-IDF."""

    def __init__(
        self,
        bobot_kata_kunci: float = 0.6,
        bobot_tfidf: float = 0.4,
        *,
        keyword_grader: KeywordGrader | None = None,
        tfidf_grader: TfidfGrader | None = None,
        ambang_lulus: float = 60.0,
    ) -> None:
        if bobot_kata_kunci < 0 or bobot_tfidf < 0:
            raise ValueError("Bobot grader tidak boleh negatif.")
        total = bobot_kata_kunci + bobot_tfidf
        if total <= 0:
            raise ValueError("Jumlah bobot kata kunci dan TF-IDF harus lebih dari 0.")
        if not 0.0 <= ambang_lulus <= 100.0:
            raise ValueError("ambang_lulus harus berada di rentang 0-100.")

        self.__bobot_kata_kunci = float(bobot_kata_kunci) / total
        self.__bobot_tfidf = float(bobot_tfidf) / total
        self.__keyword_grader = keyword_grader or KeywordGrader(ambang_lulus)
        self.__tfidf_grader = tfidf_grader or TfidfGrader(ambang_lulus=ambang_lulus)
        self.__ambang_lulus = float(ambang_lulus)

    @property
    def bobot_kata_kunci(self) -> float:
        return self.__bobot_kata_kunci

    @property
    def bobot_tfidf(self) -> float:
        return self.__bobot_tfidf

    def nilai(self, jawaban: str, rubrik: Rubrik) -> HasilJawaban:
        hasil_kw = self.__keyword_grader.nilai(jawaban, rubrik)
        hasil_tf = self.__tfidf_grader.nilai(jawaban, rubrik)
        skor_akhir = round(
            (self.__bobot_kata_kunci * hasil_kw.skor)
            + (self.__bobot_tfidf * hasil_tf.skor),
            2,
        )
        kualitas = self.petakan_skor_ke_kualitas(skor_akhir)
        ringkasan_skor = (
            f"Skor gabungan {skor_akhir:.1f} "
            f"(Rubrik kata kunci: {hasil_kw.skor:.1f}, TF-IDF: {hasil_tf.skor:.1f})."
        )
        detail = (
            f" Konsep yang belum disebut: {', '.join(hasil_kw.konsep_hilang)}."
            if hasil_kw.konsep_hilang
            else " Semua konsep utama sudah tercakup."
        )

        return HasilJawaban(
            benar=skor_akhir >= self.__ambang_lulus,
            skor=skor_akhir,
            kualitas_saran=kualitas,
            konsep_tercakup=hasil_kw.konsep_tercakup,
            konsep_hilang=hasil_kw.konsep_hilang,
            umpan_balik=ringkasan_skor + detail,
        )
