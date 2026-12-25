"""Connexion a PostgreSQL. Les parametres viennent du fichier .env (PGHOST, PGPASSWORD...)."""
from pathlib import Path

import psycopg
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[1]


def connexion():
    load_dotenv(RACINE / ".env")
    return psycopg.connect(connect_timeout=10)
