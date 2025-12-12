"""Funções utilitárias para conexão com DB e normalização."""
import os
from sqlalchemy import create_engine
from dotenv import load_dotenv
import re

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
if not DATABASE_URL:
    user = os.getenv('POSTGRES_USER')
    pw = os.getenv('POSTGRES_PASSWORD')
    host = os.getenv('POSTGRES_HOST', 'db')
    port = os.getenv('POSTGRES_PORT', '5432')
    db = os.getenv('POSTGRES_DB')
    DATABASE_URL = f"postgresql+psycopg2://{user}:{pw}@{host}:{port}/{db}"

_engine = None

def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    return _engine


def sanitize_table_name(name: str) -> str:
    # Remove extension, spaces, percent-encodings, accents, etc
    n = re.sub(r"\.xlsx?$", "", name, flags=re.I)
    n = n.replace('%20', ' ')
    n = re.sub(r"[^0-9a-zA-Z]+", "_", n)
    n = re.sub(r"_+", "_", n)
    return n.strip('_').lower()
