from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from models import Card, Deck, Pengguna, Question, ReviewLog
from utils.exceptions import DatabaseError, UsernameSudahDipakaiError


class Repository:
    def __init__(
        self,
        db_path: str | Path = "data/bagbugbag.db",
        user_id: str | None = None,
    ) -> None:
        self.__db_path = Path(db_path)
        # None = tanpa filter pemilik (mode CLI dan data bersama)
        self.__user_id = user_id
        if self.__db_path.parent and str(self.__db_path.parent) != ".":
            self.__db_path.parent.mkdir(parents=True, exist_ok=True)
        self._inisialisasi_skema()

    @property
    def db_path(self) -> Path:
        return self.__db_path

    @property
    def user_id(self) -> str | None:
        return self.__user_id

    def untuk_pengguna(self, pengguna: Pengguna) -> Repository:
        """Repository yang hanya melihat dan mengubah deck milik satu pengguna."""
        if not isinstance(pengguna, Pengguna):
            raise TypeError("Parameter pengguna harus bertipe Pengguna.")
        return Repository(self.__db_path, user_id=pengguna.user_id)

    def _filter_pemilik(self, kolom: str = "user_id") -> tuple[str, tuple[object, ...]]:
        if self.__user_id is None:
            return "1 = 1", ()
        return f"{kolom} = ?", (self.__user_id,)

    @contextmanager
    def _koneksi(self) -> Iterator[sqlite3.Connection]:
        conn: sqlite3.Connection | None = None
        try:
            conn = sqlite3.connect(self.__db_path)
            conn.row_factory = sqlite3.Row
            # aktifkan foreign key biar ON DELETE CASCADE jalan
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
                self._migrasi_skema_lama(conn)
        except OSError as err:
            raise DatabaseError("inisialisasi_skema", str(err)) from err

    @staticmethod
    def _migrasi_skema_lama(conn: sqlite3.Connection) -> None:
        # database dari versi sebelum fitur akun belum punya kolom ini
        kolom = {row["name"] for row in conn.execute("PRAGMA table_info(decks)")}
        if "mata_kuliah" not in kolom:
            conn.execute(
                "ALTER TABLE decks ADD COLUMN mata_kuliah TEXT NOT NULL DEFAULT 'Umum'"
            )
        if "user_id" not in kolom:
            conn.execute(
                "ALTER TABLE decks ADD COLUMN user_id TEXT "
                "REFERENCES users(user_id) ON DELETE CASCADE"
            )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_decks_user ON decks(user_id)")

    def simpan_pengguna(self, pengguna: Pengguna) -> None:
        if not isinstance(pengguna, Pengguna):
            raise TypeError("Parameter pengguna harus bertipe Pengguna.")
        if self.cari_pengguna(pengguna.username) is not None:
            raise UsernameSudahDipakaiError(pengguna.username)
        with self._koneksi() as conn:
            conn.execute(
                """
                INSERT INTO users (
                    user_id, username, nama_lengkap, password_hash, salt, dibuat_pada
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    pengguna.user_id,
                    pengguna.username,
                    pengguna.nama_lengkap,
                    pengguna.password_hash,
                    pengguna.salt,
                    pengguna.dibuat_pada.isoformat(),
                ),
            )

    def cari_pengguna(self, username: str) -> Pengguna | None:
        with self._koneksi() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?",
                (username.strip().lower(),),
            ).fetchone()
        if row is None:
            return None
        return Pengguna(
            username=str(row["username"]),
            nama_lengkap=str(row["nama_lengkap"]),
            password_hash=str(row["password_hash"]),
            salt=str(row["salt"]),
            user_id=str(row["user_id"]),
            dibuat_pada=datetime.fromisoformat(str(row["dibuat_pada"])),
        )

    def _pastikan_deck_boleh_diubah(self, conn: sqlite3.Connection, deck_id: str) -> None:
        if self.__user_id is None:
            return
        row = conn.execute(
            "SELECT user_id FROM decks WHERE deck_id = ?", (deck_id,)
        ).fetchone()
        if row is not None and row["user_id"] != self.__user_id:
            raise DatabaseError("akses_deck", f"Deck '{deck_id}' milik pengguna lain.")

    def _pastikan_kartu_boleh_diubah(self, conn: sqlite3.Connection, card_id: str) -> None:
        if self.__user_id is None:
            return
        row = conn.execute(
            "SELECT d.user_id FROM cards c JOIN decks d ON d.deck_id = c.deck_id "
            "WHERE c.card_id = ?",
            (card_id,),
        ).fetchone()
        if row is not None and row["user_id"] != self.__user_id:
            raise DatabaseError("akses_kartu", f"Kartu '{card_id}' milik pengguna lain.")

    def simpan_deck(self, deck: Deck) -> None:
        if not isinstance(deck, Deck):
            raise TypeError("Parameter deck harus bertipe Deck.")

        try:
            with self._koneksi() as conn:
                self._pastikan_deck_boleh_diubah(conn, deck.deck_id)
                conn.execute(
                    """
                    INSERT INTO decks (deck_id, nama, deskripsi, mata_kuliah, user_id)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(deck_id) DO UPDATE SET
                        nama = excluded.nama,
                        deskripsi = excluded.deskripsi,
                        mata_kuliah = excluded.mata_kuliah
                    """,
                    (
                        deck.deck_id,
                        deck.nama,
                        deck.deskripsi,
                        deck.mata_kuliah,
                        self.__user_id,
                    ),
                )

                for kartu in deck:
                    self._pastikan_kartu_boleh_diubah(conn, kartu.card_id)
                    self._upsert_kartu_pada_koneksi(conn, deck.deck_id, kartu)
        except DatabaseError:
            raise
        except Exception as err:
            raise DatabaseError("simpan_deck", str(err)) from err

    def simpan_kartu(self, deck_id: str, kartu: Card) -> None:
        if not isinstance(kartu, Card):
            raise TypeError("Parameter kartu harus bertipe Card.")
        with self._koneksi() as conn:
            self._pastikan_deck_boleh_diubah(conn, deck_id)
            self._pastikan_kartu_boleh_diubah(conn, kartu.card_id)
            self._upsert_kartu_pada_koneksi(conn, deck_id, kartu)

    @staticmethod
    def _upsert_kartu_pada_koneksi(
        conn: sqlite3.Connection,
        deck_id: str,
        kartu: Card,
    ) -> None:
        question_json = json.dumps(kartu.question.to_dict(), ensure_ascii=False)
        # insert baru atau update kalau card_id sudah ada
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
        filter_sql, filter_param = self._filter_pemilik()
        with self._koneksi() as conn:
            row_deck = conn.execute(
                "SELECT deck_id, nama, deskripsi, mata_kuliah FROM decks "
                f"WHERE deck_id = ? AND {filter_sql}",
                (deck_id, *filter_param),
            ).fetchone()
            if row_deck is None:
                return None

            deck = Deck(
                nama=str(row_deck["nama"]),
                deskripsi=str(row_deck["deskripsi"]),
                deck_id=str(row_deck["deck_id"]),
                mata_kuliah=str(row_deck["mata_kuliah"]),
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
        filter_sql, filter_param = self._filter_pemilik()
        with self._koneksi() as conn:
            rows = conn.execute(
                f"SELECT deck_id FROM decks WHERE {filter_sql} ORDER BY rowid ASC",
                filter_param,
            ).fetchall()

        hasil: list[Deck] = []
        for row in rows:
            deck = self.muat_deck(str(row["deck_id"]))
            if deck is not None:
                hasil.append(deck)
        return hasil

    def hapus_deck(self, deck_id: str) -> bool:
        filter_sql, filter_param = self._filter_pemilik()
        with self._koneksi() as conn:
            cursor = conn.execute(
                f"DELETE FROM decks WHERE deck_id = ? AND {filter_sql}",
                (deck_id, *filter_param),
            )
            return cursor.rowcount > 0

    def hapus_kartu(self, card_id: str) -> bool:
        filter_sql, filter_param = self._filter_pemilik()
        with self._koneksi() as conn:
            cursor = conn.execute(
                "DELETE FROM cards WHERE card_id = ? AND deck_id IN "
                f"(SELECT deck_id FROM decks WHERE {filter_sql})",
                (card_id, *filter_param),
            )
            return cursor.rowcount > 0

    def daftar_mata_kuliah(self) -> list[str]:
        filter_sql, filter_param = self._filter_pemilik()
        with self._koneksi() as conn:
            rows = conn.execute(
                f"SELECT mata_kuliah FROM decks WHERE {filter_sql} "
                "GROUP BY mata_kuliah ORDER BY MIN(rowid)",
                filter_param,
            ).fetchall()
        return [str(row["mata_kuliah"]) for row in rows]

    def simpan_review_log(self, deck_id: str, log: ReviewLog) -> None:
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
        klausa: list[str] = []
        params: list[object] = []

        if deck_id is not None:
            klausa.append("deck_id = ?")
            params.append(deck_id)
        if card_id is not None:
            klausa.append("card_id = ?")
            params.append(card_id)

        if self.__user_id is not None:
            klausa.append("deck_id IN (SELECT deck_id FROM decks WHERE user_id = ?)")
            params.append(self.__user_id)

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
