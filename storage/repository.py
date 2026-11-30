"""Lapisan persistensi database SQLite untuk Deck, Card, dan ReviewLog."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from models import Card, Deck, Question, ReviewLog
from utils.exceptions import DatabaseError


class Repository:
    """Mengelola penyimpanan dan pembacaan data BagBugBag pada database SQLite."""

    def __init__(self, db_path: str | Path = "data/bagbugbag.db") -> None:
        self.__db_path = Path(db_path)
        if self.__db_path.parent and str(self.__db_path.parent) != ".":
            self.__db_path.parent.mkdir(parents=True, exist_ok=True)
        self._inisialisasi_skema()

    @property
    def db_path(self) -> Path:
        return self.__db_path

    @contextmanager
    def _koneksi(self) -> Iterator[sqlite3.Connection]:
        """Membuka koneksi SQLite, mengaktifkan foreign keys, commit/rollback, dan menutup koneksi."""
        conn: sqlite3.Connection | None = None
        try:
            conn = sqlite3.connect(self.__db_path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            yield conn
            conn.commit()
        except sqlite3.Error as err:
            if conn is not None:
                conn.rollback()
            raise DatabaseError("koneksi/transaksi", str(err)) from err
        finally:
            if conn is not None:
                conn.close()

    def _inisialisasi_skema(self) -> None:
        schema_path = Path(__file__).with_name("schema.sql")
        try:
            with open(schema_path, "r", encoding="utf-8") as file:
                skrip_sql = file.read()
            with self._koneksi() as conn:
                conn.executescript(skrip_sql)
        except OSError as err:
            raise DatabaseError("inisialisasi_skema", str(err)) from err

    def simpan_deck(self, deck: Deck) -> None:
        """Menyimpan atau memperbarui Deck beserta seluruh Card di dalamnya."""
        if not isinstance(deck, Deck):
            raise TypeError("Parameter deck harus bertipe Deck.")

        try:
            with self._koneksi() as conn:
                conn.execute(
                    """
                    INSERT INTO decks (deck_id, nama, deskripsi)
                    VALUES (?, ?, ?)
                    ON CONFLICT(deck_id) DO UPDATE SET
                        nama = excluded.nama,
                        deskripsi = excluded.deskripsi
                    """,
                    (deck.deck_id, deck.nama, deck.deskripsi),
                )

                for kartu in deck:
                    self._upsert_kartu_pada_koneksi(conn, deck.deck_id, kartu)
        except DatabaseError:
            raise
        except Exception as err:
            raise DatabaseError("simpan_deck", str(err)) from err

    def simpan_kartu(self, deck_id: str, kartu: Card) -> None:
        """Menyimpan atau memperbarui satu objek Card pada Deck tertentu."""
        if not isinstance(kartu, Card):
            raise TypeError("Parameter kartu harus bertipe Card.")
        with self._koneksi() as conn:
            self._upsert_kartu_pada_koneksi(conn, deck_id, kartu)

    @staticmethod
    def _upsert_kartu_pada_koneksi(
        conn: sqlite3.Connection,
        deck_id: str,
        kartu: Card,
    ) -> None:
        question_json = json.dumps(kartu.question.to_dict(), ensure_ascii=False)
        conn.execute(
            """
            INSERT INTO cards (
                card_id, deck_id, question_json, ease_factor,
                interval_hari, repetitions, due_date, total_reviews, total_salah
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(card_id) DO UPDATE SET
                deck_id = excluded.deck_id,
                question_json = excluded.question_json,
                ease_factor = excluded.ease_factor,
                interval_hari = excluded.interval_hari,
                repetitions = excluded.repetitions,
                due_date = excluded.due_date,
                total_reviews = excluded.total_reviews,
                total_salah = excluded.total_salah
            """,
            (
                kartu.card_id,
                deck_id,
                question_json,
                kartu.ease_factor,
                kartu.interval,
                kartu.repetitions,
                kartu.due_date.isoformat(),
                kartu.total_reviews,
                kartu.total_salah,
            ),
        )

    def muat_deck(self, deck_id: str) -> Deck | None:
        """Memuat satu Deck lengkap dengan seluruh Card-nya berdasarkan deck_id."""
        with self._koneksi() as conn:
            row_deck = conn.execute(
                "SELECT deck_id, nama, deskripsi FROM decks WHERE deck_id = ?",
                (deck_id,),
            ).fetchone()
            if row_deck is None:
                return None

            deck = Deck(
                nama=str(row_deck["nama"]),
                deskripsi=str(row_deck["deskripsi"]),
                deck_id=str(row_deck["deck_id"]),
            )
            rows_card = conn.execute(
                """
                SELECT card_id, question_json, ease_factor, interval_hari,
                       repetitions, due_date, total_reviews, total_salah
                FROM cards
                WHERE deck_id = ?
                ORDER BY rowid ASC
                """,
                (deck_id,),
            ).fetchall()

            for row in rows_card:
                deck.tambah_kartu(self._bangun_card_dari_row(row))
            return deck

    def muat_semua_deck(self) -> list[Deck]:
        """Memuat seluruh Deck yang tersimpan di database SQLite."""
        with self._koneksi() as conn:
            rows = conn.execute(
                "SELECT deck_id FROM decks ORDER BY rowid ASC"
            ).fetchall()

        hasil: list[Deck] = []
        for row in rows:
            deck = self.muat_deck(str(row["deck_id"]))
            if deck is not None:
                hasil.append(deck)
        return hasil

    def hapus_deck(self, deck_id: str) -> bool:
        """Menghapus Deck beserta seluruh Card dan ReviewLog terkait (CASCADE)."""
        with self._koneksi() as conn:
            cursor = conn.execute(
                "DELETE FROM decks WHERE deck_id = ?", (deck_id,)
            )
            return cursor.rowcount > 0

    def simpan_review_log(self, deck_id: str, log: ReviewLog) -> None:
        """Menyimpan satu entri ReviewLog ke tabel review_logs."""
        if not isinstance(log, ReviewLog):
            raise TypeError("Parameter log harus bertipe ReviewLog.")

        with self._koneksi() as conn:
            conn.execute(
                """
                INSERT INTO review_logs (
                    card_id, deck_id, kualitas, skor,
                    interval_baru, ease_factor_baru, waktu_review
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    log.card_id,
                    deck_id,
                    log.kualitas,
                    log.skor,
                    log.interval_baru,
                    log.ease_factor_baru,
                    log.waktu_review.isoformat(),
                ),
            )

    def ambil_riwayat(
        self,
        deck_id: str | None = None,
        card_id: str | None = None,
    ) -> list[ReviewLog]:
        """Mengambil daftar ReviewLog dengan filter opsional deck_id dan/atau card_id."""
        klausa: list[str] = []
        params: list[object] = []

        if deck_id is not None:
            klausa.append("deck_id = ?")
            params.append(deck_id)
        if card_id is not None:
            klausa.append("card_id = ?")
            params.append(card_id)

        query = (
            "SELECT card_id, kualitas, skor, interval_baru, ease_factor_baru, waktu_review "
            "FROM review_logs"
        )
        if klausa:
            query += " WHERE " + " AND ".join(klausa)
        query += " ORDER BY log_id ASC"

        with self._koneksi() as conn:
            rows = conn.execute(query, params).fetchall()

        return [
            ReviewLog(
                card_id=str(row["card_id"]),
                kualitas=int(row["kualitas"]),
                skor=float(row["skor"]),
                interval_baru=int(row["interval_baru"]),
                ease_factor_baru=float(row["ease_factor_baru"]),
                waktu_review=datetime.fromisoformat(str(row["waktu_review"])),
            )
            for row in rows
        ]

    @staticmethod
    def _bangun_card_dari_row(row: sqlite3.Row) -> Card:
        try:
            data_soal = json.loads(str(row["question_json"]))
            question = Question.from_dict(data_soal)
            return Card(
                question=question,
                card_id=str(row["card_id"]),
                ease_factor=float(row["ease_factor"]),
                interval=int(row["interval_hari"]),
                repetitions=int(row["repetitions"]),
                due_date=date.fromisoformat(str(row["due_date"])),
                total_reviews=int(row["total_reviews"]),
                total_salah=int(row["total_salah"]),
            )
        except (ValueError, KeyError, json.JSONDecodeError) as err:
            raise DatabaseError("deserialisasi_kartu", str(err)) from err