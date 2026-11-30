"""Modul file handling untuk impor/ekspor Deck (JSON), laporan riwayat (CSV), dan log."""

from __future__ import annotations

import csv
import json
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from pathlib import Path

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models import Card, Deck, Question, ReviewLog
from utils.exceptions import BagBugBagError


def _pastikan_folder_induk(path: str | Path) -> Path:
    tujuan = Path(path)
    if tujuan.parent and str(tujuan.parent) != ".":
        tujuan.parent.mkdir(parents=True, exist_ok=True)
    return tujuan


def ekspor_deck_json(deck: Deck, path: str | Path) -> Path:
    """Mengekspor satu Deck beserta seluruh Card-nya ke satu dokumen JSON."""
    from models import Deck

    if not isinstance(deck, Deck):
        raise TypeError("Parameter deck harus bertipe Deck.")

    tujuan = _pastikan_folder_induk(path)
    dokumen = {
        "deck_id": deck.deck_id,
        "nama": deck.nama,
        "deskripsi": deck.deskripsi,
        "cards": [
            {
                "card_id": kartu.card_id,
                "ease_factor": kartu.ease_factor,
                "interval": kartu.interval,
                "repetitions": kartu.repetitions,
                "due_date": kartu.due_date.isoformat(),
                "total_reviews": kartu.total_reviews,
                "total_salah": kartu.total_salah,
                "question": kartu.question.to_dict(),
            }
            for kartu in deck
        ],
    }

    with open(tujuan, "w", encoding="utf-8") as file:
        json.dump(dokumen, file, ensure_ascii=False, indent=2)
    return tujuan


def impor_deck_json(path: str | Path) -> Deck:
    """Membaca file JSON bank soal dan membangun kembali objek Deck beserta Card-nya."""
    from models import Card, Deck, Question

    sumber = Path(path)
    try:
        with open(sumber, "r", encoding="utf-8") as file:
            dokumen = json.load(file)
    except FileNotFoundError as err:
        raise BagBugBagError(f"File JSON tidak ditemukan: {sumber}") from err
    except json.JSONDecodeError as err:
        raise BagBugBagError(f"Format JSON tidak valid pada {sumber}: {err}") from err

    if not isinstance(dokumen, dict) or "nama" not in dokumen:
        raise BagBugBagError("Struktur JSON Deck wajib memiliki key 'nama'.")

    deck = Deck(
        nama=str(dokumen["nama"]),
        deskripsi=str(dokumen.get("deskripsi", "")),
        deck_id=str(dokumen["deck_id"]) if dokumen.get("deck_id") else None,
    )

    daftar_cards = dokumen.get("cards", [])
    if not isinstance(daftar_cards, list):
        raise BagBugBagError("Key 'cards' pada JSON Deck harus berupa list.")

    for item in daftar_cards:
        if not isinstance(item, dict) or "question" not in item:
            raise BagBugBagError("Setiap elemen pada 'cards' wajib memuat objek 'question'.")

        question = Question.from_dict(item["question"])
        due_raw = item.get("due_date")
        due_parsed = date.fromisoformat(str(due_raw)) if due_raw else date.today()

        kartu = Card(
            question=question,
            card_id=str(item["card_id"]) if item.get("card_id") else None,
            ease_factor=float(item.get("ease_factor", Card.DEFAULT_EASE_FACTOR)),
            interval=int(item.get("interval", 0)),
            repetitions=int(item.get("repetitions", 0)),
            due_date=due_parsed,
            total_reviews=int(item.get("total_reviews", 0)),
            total_salah=int(item.get("total_salah", 0)),
        )
        deck.tambah_kartu(kartu)

    return deck


def ekspor_riwayat_csv(riwayat: Sequence[ReviewLog], path: str | Path) -> Path:
    """Mengekspor daftar ReviewLog ke file CSV."""
    tujuan = _pastikan_folder_induk(path)
    header = [
        "waktu_review",
        "card_id",
        "kualitas",
        "skor",
        "interval_baru",
        "ease_factor_baru",
    ]

    with open(tujuan, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)

        for log in riwayat:
            writer.writerow(
                [
                    log.waktu_review.isoformat(timespec="seconds"),
                    log.card_id,
                    log.kualitas,
                    log.skor,
                    log.interval_baru,
                    log.ease_factor_baru,
                ]
            )

    return tujuan


def ekspor_ringkasan_json(ringkasan: Mapping[str, object], path: str | Path) -> Path:
    """Menyimpan dictionary ringkasan analitik ke file JSON."""
    tujuan = _pastikan_folder_induk(path)

    with open(tujuan, "w", encoding="utf-8") as file:
        json.dump(dict(ringkasan), file, ensure_ascii=False, indent=2)

    return tujuan


def catat_log_aktivitas(pesan: str, path: str | Path = "data/aktivitas.log") -> Path:
    """Menambahkan satu baris catatan aktivitas ber-timestamp ke file log."""
    tujuan = _pastikan_folder_induk(path)
    waktu = datetime.now().isoformat(timespec="seconds")

    with open(tujuan, "a", encoding="utf-8") as file:
        file.write(f"[{waktu}] {pesan.strip()}\n")

    return tujuan