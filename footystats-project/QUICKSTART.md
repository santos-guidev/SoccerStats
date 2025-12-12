# Guia Rápido de Início

Este guia fornece os passos essenciais para começar a usar o projeto FootyStats rapidamente.

---

## Início Rápido (Desenvolvimento Local)

### 1. Pré-requisitos

- Docker e Docker Compose instalados
- Git

### 2. Clonar e Configurar

```bash
# Clonar o repositório
git clone <seu-repositorio> footystats-project
cd footystats-project

# Criar arquivo de ambiente
cp .env.example .env

# (Opcional) Editar .env se necessário
nano .env
```

### 3. Iniciar a Aplicação

```bash
# Subir todos os serviços (Postgres, pgAdmin e Streamlit)
docker-compose up -d --build

# Aguardar alguns segundos para o Postgres inicializar
sleep 10

# Executar primeira sincronização de dados
docker-compose exec app python scripts/fetch_and_upsert.py

# Consolidar dados em uma tabela unificada
docker-compose exec app python scripts/consolidate.py
```

### 4. Acessar a Aplicação

- **Streamlit App**: http://localhost:8501
- **pgAdmin**: http://localhost:8080 (usuário: admin@local, senha: admin)

---

## Comandos Úteis

### Gerenciamento de Containers

```bash
# Ver status dos containers
docker-compose ps

# Ver logs da aplicação
docker-compose logs -f app

# Parar todos os serviços
docker-compose down

# Reiniciar serviços
docker-compose restart
```

### Sincronização de Dados

```bash
# Sincronizar dados do GitHub manualmente
docker-compose exec app python scripts/fetch_and_upsert.py

# Consolidar tabelas
docker-compose exec app python scripts/consolidate.py

# Executar ambos em sequência
docker-compose exec app python scripts/fetch_and_upsert.py && \
docker-compose exec app python scripts/consolidate.py
```

### Acesso ao Banco de Dados

```bash
# Conectar ao PostgreSQL via CLI
docker-compose exec db psql -U footy -d footystats

# Fazer backup do banco
docker-compose exec db pg_dump -U footy footystats > backup.sql

# Restaurar backup
cat backup.sql | docker-compose exec -T db psql -U footy -d footystats
```

---

## Estrutura de Dados

Após a sincronização, você terá:

- **Tabelas individuais**: Uma para cada arquivo Excel do GitHub
- **Tabela `matches_all`**: Dados consolidados e padronizados (criada após executar `consolidate.py`)
- **Tabela `sync_log`**: Registro de sincronizações realizadas

---

## Funcionalidades da Aplicação Streamlit

1. **Explorador de Tabelas**: Visualize qualquer tabela do banco de dados
2. **Simulador de Partidas**: 
   - Selecione time da casa e visitante
   - Configure número de simulações Monte Carlo
   - Veja probabilidades de vitória, empate e derrota
   - Visualize distribuição de gols totais

---

## Próximos Passos

- Consulte o **README.md** para documentação completa
- Veja **DEPLOYMENT.md** para instruções de deployment em produção
- Configure agendamento automático (cron ou systemd timer)
- Personalize a aplicação Streamlit conforme necessário

---

## Troubleshooting Rápido

### Erro: "Connection refused" ao acessar localhost:8501

```bash
# Verificar se o container está rodando
docker-compose ps

# Ver logs para identificar erro
docker-compose logs app
```

### Erro: "Database connection failed"

```bash
# Verificar se o Postgres está rodando
docker-compose ps db

# Reiniciar o banco
docker-compose restart db

# Aguardar inicialização
sleep 5
```

### Erro: "No module named 'scripts'"

```bash
# Certificar-se de executar comandos dentro do container
docker-compose exec app python scripts/fetch_and_upsert.py
```

---

## Suporte

Para mais informações, consulte a documentação completa no README.md ou abra uma issue no repositório.
