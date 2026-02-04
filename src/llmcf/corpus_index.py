import sqlite3

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS freq_verb (
  verb TEXT PRIMARY KEY,
  freq INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS freq_noun (
  noun TEXT PRIMARY KEY,
  freq INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS freq_pair (
  verb TEXT NOT NULL,
  noun TEXT NOT NULL,
  freq INTEGER NOT NULL,
  PRIMARY KEY (verb, noun)
);

CREATE INDEX IF NOT EXISTS idx_pair_verb ON freq_pair(verb);
CREATE INDEX IF NOT EXISTS idx_pair_noun ON freq_pair(noun);
"""

class CorpusDB:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("PRAGMA synchronous=NORMAL;")
        self.conn.executescript(SCHEMA_SQL)

    def close(self):
        self.conn.commit()
        self.conn.close()

    def upsert_counts(self, verb_counts, noun_counts, pair_counts):
        cur = self.conn.cursor()

        cur.executemany(
            "INSERT INTO freq_verb(verb,freq) VALUES(?,?) "
            "ON CONFLICT(verb) DO UPDATE SET freq=freq+excluded.freq",
            verb_counts.items()
        )

        cur.executemany(
            "INSERT INTO freq_noun(noun,freq) VALUES(?,?) "
            "ON CONFLICT(noun) DO UPDATE SET freq=freq+excluded.freq",
            noun_counts.items()
        )

        cur.executemany(
            "INSERT INTO freq_pair(verb,noun,freq) VALUES(?,?,?) "
            "ON CONFLICT(verb,noun) DO UPDATE SET freq=freq+excluded.freq",
            [(v, n, c) for (v, n), c in pair_counts.items()]
        )

    def commit(self):
        self.conn.commit()