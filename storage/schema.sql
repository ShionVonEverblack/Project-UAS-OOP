PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS decks (
    deck_id TEXT PRIMARY KEY,
    nama TEXT NOT NULL,
    deskripsi TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS cards (
    card_id TEXT PRIMARY KEY,
    deck_id TEXT NOT NULL,
    question_json TEXT NOT NULL,
    ease_factor REAL NOT NULL,
    interval_hari INTEGER NOT NULL,
    repetitions INTEGER NOT NULL,
    due_date TEXT NOT NULL,
    total_reviews INTEGER NOT NULL DEFAULT 0,
    total_salah INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (deck_id) REFERENCES decks(deck_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS review_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    card_id TEXT NOT NULL,
    deck_id TEXT NOT NULL,
    kualitas INTEGER NOT NULL,
    skor REAL NOT NULL,
    interval_baru INTEGER NOT NULL,
    ease_factor_baru REAL NOT NULL,
    waktu_review TEXT NOT NULL,
    FOREIGN KEY (card_id) REFERENCES cards(card_id) ON DELETE CASCADE
);