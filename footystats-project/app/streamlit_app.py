import streamlit as st
from sqlalchemy import create_engine, text
from scripts.db_utils import get_engine
import pandas as pd
import numpy as np
from scipy.stats import poisson

st.set_page_config(page_title='FootyStats — Explorer & Simulator', layout='wide')
engine = get_engine()

st.title('FootyStats Explorer & Match Simulator')

# List tables
with engine.connect() as conn:
    tables = [r[0] for r in conn.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name"))]

# Filter for matches_all first
if 'matches_all' in tables:
    tables.insert(0, tables.pop(tables.index('matches_all')))

selected = st.selectbox('Select table', tables)
if not selected:
    st.stop()

st.write(f'Showing sample from **{selected}**')

# Load table
df = pd.read_sql_table(selected, engine)
st.dataframe(df.head(100))

# If consolidated table, enable simulation
if 'home_team' in df.columns and 'away_team' in df.columns:
    st.sidebar.header('Match simulator')
    teams = sorted(pd.unique(df['home_team'].dropna().tolist() + df['away_team'].dropna().tolist()))
    home = st.sidebar.selectbox('Home team', teams)
    away = st.sidebar.selectbox('Away team', teams, index=1 if len(teams)>1 else 0)
    n_sim = st.sidebar.number_input('Monte Carlo runs', min_value=100, max_value=50000, value=5000, step=100)

    if st.sidebar.button('Simulate'):
        # Build simple lambdas based on averages
        # home attack = average goals scored by home team at home
        home_avg_scored = df[df['home_team'] == home]['goals_home_ft'].dropna()
        if len(home_avg_scored) == 0:
            home_lambda = df['goals_home_ft'].mean() or 1.2
        else:
            home_lambda = home_avg_scored.mean()
        away_avg_conceded = df[df['away_team'] == away]['goals_home_ft'].dropna()
        if len(away_avg_conceded) > 0:
            # crude combination
            away_lambda = (df[df['away_team'] == away]['goals_away_ft'].mean() if 'goals_away_ft' in df.columns else df['goals_away_ft'].mean())
        else:
            away_lambda = df['goals_away_ft'].mean() if 'goals_away_ft' in df.columns else 1.0

        # fallback
        if np.isnan(home_lambda): home_lambda = 1.2
        if np.isnan(away_lambda): away_lambda = 1.0

        # Monte Carlo
        rng = np.random.default_rng(seed=42)
        home_goals = rng.poisson(lam=home_lambda, size=n_sim)
        away_goals = rng.poisson(lam=away_lambda, size=n_sim)
        results = home_goals - away_goals
        p_home = np.mean(results > 0)
        p_draw = np.mean(results == 0)
        p_away = np.mean(results < 0)

        st.subheader('Probabilities (Monte Carlo)')
        st.write(f'Home win: **{p_home:.2%}** — Draw: **{p_draw:.2%}** — Away win: **{p_away:.2%}**')

        # distribution of total goals
        totals = home_goals + away_goals
        totals_series = pd.Series(totals)
        dist = totals_series.value_counts().sort_index()
        st.bar_chart(dist)

else:
    st.info('Table does not contain columns `home_team` and `away_team` — run consolidate.py to create `matches_all` standardized table')
