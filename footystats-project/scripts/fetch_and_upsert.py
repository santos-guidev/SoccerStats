"""
Baixa todas as planilhas .xlsx do diretório FootyStats no repositório e faz upsert no Postgres.
A rotina registra em uma tabela `sync_log` qual arquivo foi atualizado e quando.

Crie um arquivo .env (veja .env.example) com DATABASE_URL e variáveis do GitHub.

Uso: python scripts/fetch_and_upsert.py
"""
import os
import io
import logging
from datetime import datetime
import requests
import pandas as pd
from sqlalchemy.exc import SQLAlchemyError
from scripts.db_utils import get_engine, sanitize_table_name
from dotenv import load_dotenv
from tqdm import tqdm

load_dotenv()

GITHUB_API_PATH = os.getenv('GITHUB_API_PATH') or (
    'https://api.github.com/repos/futpythontrader/YouTube/contents/Bases_de_Dados/FootyStats'
)
GITHUB_RAW_BASE = os.getenv('GITHUB_RAW_BASE') or (
    'https://github.com/futpythontrader/YouTube/raw/refs/heads/main/Bases_de_Dados/FootyStats/'
)
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')

logging.basicConfig(level=os.getenv('LOG_LEVEL', 'INFO'))
log = logging.getLogger('fetcher')

HEADERS = {'Accept': 'application/vnd.github.v3+json'}
if GITHUB_TOKEN:
    HEADERS['Authorization'] = f'token {GITHUB_TOKEN}'


def list_files_from_github_api():
    resp = requests.get(GITHUB_API_PATH, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    items = resp.json()
    # items are dicts, filter for .xlsx
    files = [it for it in items if it.get('name','').lower().endswith('.xlsx')]
    return files


def download_excel_bytes(download_url: str) -> bytes:
    r = requests.get(download_url, headers=HEADERS, timeout=60)
    r.raise_for_status()
    return r.content


def df_normalize(df: pd.DataFrame) -> pd.DataFrame:
    # Basic normalization: strip column names, lower case
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df


def ensure_sync_log_table(engine):
    with engine.begin() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sync_log (
                file_name TEXT PRIMARY KEY,
                table_name TEXT,
                last_synced TIMESTAMP,
                rows_count INTEGER
            )
            """
        )


def upsert_dataframe(engine, df: pd.DataFrame, table_name: str):
    # Replace the table contents on each sync. If you need incremental upsert,
    # we can detect primary keys and merge.
    df.to_sql(table_name, engine, if_exists='replace', index=False)


def main():
    engine = get_engine()
    ensure_sync_log_table(engine)

    files = list_files_from_github_api()
    log.info(f'Found {len(files)} xlsx files in GitHub folder')

    for item in tqdm(files):
        name = item['name']
        download_url = item.get('download_url') or (GITHUB_RAW_BASE + name)
        try:
            log.info(f'Downloading {name}')
            content = download_excel_bytes(download_url)
            df = pd.read_excel(io.BytesIO(content), engine='openpyxl')
            df = df_normalize(df)
            table = sanitize_table_name(name)
            upsert_dataframe(engine, df, table)

            with engine.begin() as conn:
                conn.execute(
                    "INSERT INTO sync_log (file_name, table_name, last_synced, rows_count)\n"
                    "VALUES (%s,%s,%s,%s)\n"
                    "ON CONFLICT (file_name) DO UPDATE SET table_name=EXCLUDED.table_name, last_synced=EXCLUDED.last_synced, rows_count=EXCLUDED.rows_count",
                    (name, table, datetime.utcnow(), len(df))
                )
            log.info(f'Synced {name} -> {table} rows={len(df)}')
        except Exception as e:
            log.exception(f'Failed to sync {name}: {e}')


if __name__ == '__main__':
    main()
