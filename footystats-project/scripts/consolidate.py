"""Consolida várias tabelas do Postgres em uma tabela 'matches_all' padronizada.
Usa colunas esperadas das bases FootyStats (se existirem), caso contrário tenta mapear automaticamente.
"""
import re
from sqlalchemy import text
import pandas as pd
from scripts.db_utils import get_engine

engine = get_engine()

# Colunas alvo para padronizar (exemplo)
TARGET_COLS = [
    'date', 'home_team', 'away_team',
    'goals_home_ft', 'goals_away_ft',
    'goals_home_ht', 'goals_away_ht',
    'home_odds', 'draw_odds', 'away_odds'
]


def map_columns(df: pd.DataFrame) -> pd.DataFrame:
    # tentativa de mapear colunas com nomes comuns
    colmap = {}
    for c in df.columns:
        low = c.lower()
        if 'home' in low and 'team' in low:
            colmap[c] = 'home_team'
        elif 'away' in low and 'team' in low:
            colmap[c] = 'away_team'
        elif re.search(r'goals.*ht|ht_goals', low):
            if 'home' in low:
                colmap[c] = 'goals_home_ht'
            elif 'away' in low:
                colmap[c] = 'goals_away_ht'
        elif re.search(r'goals.*ft|ft_goals', low) or low == 'score':
            if 'home' in low:
                colmap[c] = 'goals_home_ft'
            elif 'away' in low:
                colmap[c] = 'goals_away_ft'
        elif 'date' == low or 'match_date' in low or 'date_played' in low:
            colmap[c] = 'date'
        elif 'home' in low and 'odd' in low:
            colmap[c] = 'home_odds'
        elif 'draw' in low and 'odd' in low:
            colmap[c] = 'draw_odds'
        elif 'away' in low and 'odd' in low:
            colmap[c] = 'away_odds'
    return df.rename(columns=colmap)


def consolidate_all():
    # read tables list
    with engine.connect() as conn:
        res = conn.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name"))
        tables = [r[0] for r in res]
    all_rows = []
    for t in tables:
        if t in ('sync_log', 'matches_all'):
            continue
        df = pd.read_sql_table(t, engine)
        df = map_columns(df)
        # keep only target cols if exist
        keep = [c for c in TARGET_COLS if c in df.columns]
        if not keep:
            continue
        df2 = df[keep].copy()
        df2['source_table'] = t
        all_rows.append(df2)
    if all_rows:
        big = pd.concat(all_rows, ignore_index=True)
        big.to_sql('matches_all', engine, if_exists='replace', index=False)
        print('Consolidated rows:', len(big))
    else:
        print('No tables found to consolidate')


if __name__ == '__main__':
    consolidate_all()
