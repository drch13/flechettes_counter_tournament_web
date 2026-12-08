"""Accès à la base SQLite de l'application (fichier data/flechettes.db)."""
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "flechettes.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS tournoi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    mode TEXT NOT NULL CHECK (mode IN ('toujours_plus', '501', '301')),
    sous_mode TEXT NOT NULL CHECK (sous_mode IN ('normal', 'sadique')),
    target INTEGER NOT NULL,
    date_creation TEXT NOT NULL,
    statut TEXT NOT NULL DEFAULT 'actif' CHECK (statut IN ('actif', 'archive'))
);

CREATE TABLE IF NOT EXISTS joueur (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS tournoi_joueur (
    tournoi_id INTEGER NOT NULL REFERENCES tournoi(id),
    joueur_id INTEGER NOT NULL REFERENCES joueur(id),
    PRIMARY KEY (tournoi_id, joueur_id)
);

CREATE TABLE IF NOT EXISTS match (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tournoi_id INTEGER NOT NULL REFERENCES tournoi(id),
    joueur1_id INTEGER NOT NULL REFERENCES joueur(id),
    joueur2_id INTEGER NOT NULL REFERENCES joueur(id),
    statut TEXT NOT NULL DEFAULT 'a_jouer' CHECK (statut IN ('a_jouer', 'termine')),
    vainqueur_id INTEGER REFERENCES joueur(id),
    points_match_j1 INTEGER,
    points_match_j2 INTEGER,
    manches_gagnantes INTEGER,
    date_fin TEXT,
    UNIQUE (tournoi_id, joueur1_id, joueur2_id)
);

CREATE TABLE IF NOT EXISTS manche (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id INTEGER NOT NULL REFERENCES match(id),
    numero INTEGER NOT NULL,
    joueur_id INTEGER NOT NULL REFERENCES joueur(id),
    score INTEGER NOT NULL,
    bust INTEGER NOT NULL DEFAULT 0,
    cloturee INTEGER NOT NULL DEFAULT 0,
    UNIQUE (match_id, numero, joueur_id)
);

CREATE TABLE IF NOT EXISTS lancer (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    manche_id INTEGER NOT NULL REFERENCES manche(id),
    numero INTEGER NOT NULL,
    zone TEXT NOT NULL,
    points_bruts INTEGER NOT NULL,
    points_retenus INTEGER NOT NULL
);
"""


def get_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    with conn:
        conn.executescript(SCHEMA)
    conn.close()
