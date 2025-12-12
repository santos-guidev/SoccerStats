# FootyStats ETL + Web app — Projeto completo

Este repositório contém **todo o código** e **passo-a-passo** para: baixar automaticamente as bases Excel do GitHub (pasta `Bases_de_Dados/FootyStats`), salvar/atualizar essas bases em um banco PostgreSQL, consolidar dados e expor uma **Streamlit** simples para explorar e simular jogos usando modelos Poisson.

> Arquivos incluídos aqui: código Python, `Dockerfile`, `docker-compose.yml`, configuração de cron/systemd, workflow GitHub Actions (opcional), e instruções detalhadas de instalação.

---

## Estrutura do projeto

```
footystats-project/
├── README.md
├── .env.example
├── docker-compose.yml
├── Dockerfile.app
├── requirements.txt
├── scripts/
│   ├── fetch_and_upsert.py
│   ├── consolidate.py
│   └── db_utils.py
├── app/
│   └── streamlit_app.py
├── cron/
│   ├── fetcher.cron.txt
│   └── fetcher.service
├── .github/
│   └── workflows/
│       └── nightly-sync.yml
└── LICENSE
```

---

# 1) Configurações iniciais (pré-requisitos)

* Docker & Docker Compose (recomendado) **ou** Python 3.10+ com PostgreSQL disponível
* Git
* (Opcional) GitHub token se desejar usar GitHub API sem limitação de rate

---

# 2) Variáveis de ambiente

Crie um arquivo `.env` baseado em `.env.example` no diretório raiz.

`.env.example`:

```env
# Postgres
POSTGRES_USER=footy
POSTGRES_PASSWORD=footy2025
POSTGRES_DB=footystats
POSTGRES_PORT=5432
POSTGRES_HOST=db

# SQLAlchemy URL (override se quiser)
DATABASE_URL=postgresql+psycopg2://footy:footy2025@db:5432/footystats

# GitHub (opcional) - aumenta limites da API
GITHUB_TOKEN=

# Base path for footystats raw files
GITHUB_API_PATH=https://api.github.com/repos/futpythontrader/YouTube/contents/Bases_de_Dados/FootyStats
GITHUB_RAW_BASE=https://github.com/futpythontrader/YouTube/raw/refs/heads/main/Bases_de_Dados/FootyStats/

# App
STREAMLIT_PORT=8501

# Logging
LOG_LEVEL=INFO
```

---

# 3) Como rodar localmente (passo a passo)

1. Clone o repositório

```bash
git clone <seu-repo> footystats-project
cd footystats-project
cp .env.example .env
# edite .env com as credenciais corretas
```

2. Rodar via Docker Compose (recomendado):

```bash
docker compose up -d --build
# aguarde o Postgres iniciar
# acesse Streamlit em http://localhost:8501
```

3. Rodar o fetcher manualmente (uma vez, para testar):

```bash
docker compose exec app python scripts/fetch_and_upsert.py
# ou rodar localmente com o mesmo .env:
python3 scripts/fetch_and_upsert.py
```

4. Rodar a consolidação:

```bash
python scripts/consolidate.py
```

5. Acessar pgAdmin em [http://localhost:8080](http://localhost:8080) (usuário: admin@local / senha: admin) e conferir as tabelas.

---

# 4) Agendando execução à meia-noite

Você tem 2 opções principais:

### a) Cron no host (simples)

Adicione (edite o caminho para python e para o script):

```
0 0 * * * /usr/bin/python3 /opt/footy/scripts/fetch_and_upsert.py >> /var/log/footy_fetch.log 2>&1
```

Para instalar:

```bash
sudo crontab -e
# cole a linha acima
sudo systemctl restart cron
```

### b) systemd timer (mais robusto)

Crie `/etc/systemd/system/footy-fetch.service` e `/etc/systemd/system/footy-fetch.timer` (veja a pasta `cron/` neste projeto) e ative:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now footy-fetch.timer
```

---

# 5) Notas de arquitetura e extensões possíveis

* Hoje o `fetch_and_upsert.py` substitui a tabela inteira por simplicidade.
* Para bases muito grandes, usar `COPY` via CSV é mais eficiente.
* Para versionamento, você pode salvar os arquivos brutos em um S3/local object storage antes de importar.
* Para autenticação ao GitHub com token, setar `GITHUB_TOKEN` em `.env` ou nos secrets do GitHub Actions.
* Posso adicionar rotinas de limpeza, índices no Postgres, ou views materializadas para acelerar consultas.
