# Guia de Deployment para Servidor de Produção

Este documento fornece instruções detalhadas para fazer o deployment do projeto FootyStats em um servidor de produção com domínio próprio.

---

## Pré-requisitos

Antes de começar, certifique-se de ter:

* **Servidor VPS** (Ubuntu 20.04+ recomendado) com acesso SSH
* **Domínio registrado** apontando para o IP do servidor
* **Docker e Docker Compose** instalados no servidor
* **Nginx** para proxy reverso (opcional mas recomendado)
* **Certificado SSL** (Let's Encrypt via Certbot)

---

## 1. Preparação do Servidor

### 1.1 Atualizar o sistema

```bash
sudo apt update && sudo apt upgrade -y
```

### 1.2 Instalar Docker e Docker Compose

```bash
# Instalar Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Adicionar usuário ao grupo docker
sudo usermod -aG docker $USER

# Instalar Docker Compose
sudo apt install docker-compose -y

# Verificar instalação
docker --version
docker-compose --version
```

### 1.3 Instalar Nginx

```bash
sudo apt install nginx -y
sudo systemctl enable nginx
sudo systemctl start nginx
```

---

## 2. Configuração do Projeto

### 2.1 Clonar o repositório

```bash
cd /opt
sudo git clone <seu-repositorio> footystats-project
sudo chown -R $USER:$USER /opt/footystats-project
cd /opt/footystats-project
```

### 2.2 Configurar variáveis de ambiente

```bash
cp .env.example .env
nano .env
```

Edite as seguintes variáveis:

```env
POSTGRES_USER=footy_prod
POSTGRES_PASSWORD=<senha-forte-aqui>
POSTGRES_DB=footystats_prod
POSTGRES_HOST=db
STREAMLIT_PORT=8501
```

---

## 3. Configuração do Nginx como Proxy Reverso

### 3.1 Criar configuração do site

```bash
sudo nano /etc/nginx/sites-available/footystats
```

Adicione o seguinte conteúdo (substitua `seu-dominio.com` pelo seu domínio):

```nginx
server {
    listen 80;
    server_name seu-dominio.com www.seu-dominio.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
    }
}
```

### 3.2 Ativar o site

```bash
sudo ln -s /etc/nginx/sites-available/footystats /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## 4. Configuração de SSL com Let's Encrypt

### 4.1 Instalar Certbot

```bash
sudo apt install certbot python3-certbot-nginx -y
```

### 4.2 Obter certificado SSL

```bash
sudo certbot --nginx -d seu-dominio.com -d www.seu-dominio.com
```

Siga as instruções interativas. O Certbot irá automaticamente configurar o Nginx para usar HTTPS.

### 4.3 Renovação automática

O Certbot instala automaticamente um timer systemd para renovação. Verifique:

```bash
sudo systemctl status certbot.timer
```

---

## 5. Iniciar a Aplicação

### 5.1 Subir os containers

```bash
cd /opt/footystats-project
docker-compose up -d --build
```

### 5.2 Verificar status

```bash
docker-compose ps
docker-compose logs -f app
```

### 5.3 Executar primeira sincronização

```bash
docker-compose exec app python scripts/fetch_and_upsert.py
docker-compose exec app python scripts/consolidate.py
```

---

## 6. Configurar Agendamento Automático

### 6.1 Criar script de sincronização

```bash
sudo nano /usr/local/bin/footy-sync.sh
```

Adicione:

```bash
#!/bin/bash
cd /opt/footystats-project
docker-compose exec -T app python scripts/fetch_and_upsert.py
docker-compose exec -T app python scripts/consolidate.py
```

Torne executável:

```bash
sudo chmod +x /usr/local/bin/footy-sync.sh
```

### 6.2 Configurar cron

```bash
sudo crontab -e
```

Adicione:

```
0 0 * * * /usr/local/bin/footy-sync.sh >> /var/log/footy_sync.log 2>&1
```

---

## 7. Configuração de Firewall

### 7.1 Configurar UFW (Ubuntu Firewall)

```bash
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw enable
sudo ufw status
```

---

## 8. Monitoramento e Manutenção

### 8.1 Verificar logs

```bash
# Logs da aplicação
docker-compose logs -f app

# Logs do Nginx
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log

# Logs de sincronização
sudo tail -f /var/log/footy_sync.log
```

### 8.2 Backup do banco de dados

Crie um script de backup:

```bash
sudo nano /usr/local/bin/footy-backup.sh
```

Adicione:

```bash
#!/bin/bash
BACKUP_DIR="/opt/backups/footystats"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR

docker-compose exec -T db pg_dump -U footy_prod footystats_prod | gzip > $BACKUP_DIR/backup_$DATE.sql.gz

# Manter apenas os últimos 7 dias
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +7 -delete
```

Torne executável e agende:

```bash
sudo chmod +x /usr/local/bin/footy-backup.sh
sudo crontab -e
```

Adicione:

```
0 2 * * * /usr/local/bin/footy-backup.sh
```

### 8.3 Atualizar a aplicação

```bash
cd /opt/footystats-project
git pull
docker-compose down
docker-compose up -d --build
```

---

## 9. Otimizações de Performance

### 9.1 Configurar cache no Nginx

Edite `/etc/nginx/sites-available/footystats` e adicione:

```nginx
location ~* \.(jpg|jpeg|png|gif|ico|css|js)$ {
    expires 1y;
    add_header Cache-Control "public, immutable";
}
```

### 9.2 Limitar recursos do Docker

Edite `docker-compose.yml` e adicione limites:

```yaml
services:
  app:
    # ... outras configurações
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
```

---

## 10. Segurança Adicional

### 10.1 Desabilitar acesso direto ao pgAdmin

Se não precisar do pgAdmin em produção, comente ou remova do `docker-compose.yml`:

```yaml
# pgadmin:
#   image: dpage/pgadmin4
#   ...
```

### 10.2 Configurar autenticação no Streamlit

Crie um arquivo `config.toml`:

```bash
mkdir -p ~/.streamlit
nano ~/.streamlit/config.toml
```

Adicione:

```toml
[server]
enableCORS = false
enableXsrfProtection = true
```

---

## 11. Troubleshooting

### Problema: Aplicação não inicia

```bash
# Verificar logs
docker-compose logs app

# Verificar se as portas estão em uso
sudo netstat -tulpn | grep 8501

# Reiniciar containers
docker-compose restart
```

### Problema: Banco de dados não conecta

```bash
# Verificar se o container do banco está rodando
docker-compose ps

# Testar conexão
docker-compose exec db psql -U footy_prod -d footystats_prod -c "SELECT 1;"
```

### Problema: Certificado SSL não renova

```bash
# Testar renovação manualmente
sudo certbot renew --dry-run

# Verificar logs
sudo journalctl -u certbot.timer
```

---

## 12. Checklist de Deployment

- [ ] Servidor configurado e atualizado
- [ ] Docker e Docker Compose instalados
- [ ] Domínio apontando para o IP do servidor
- [ ] Nginx instalado e configurado
- [ ] Certificado SSL obtido e configurado
- [ ] Variáveis de ambiente configuradas
- [ ] Aplicação rodando via Docker Compose
- [ ] Primeira sincronização executada com sucesso
- [ ] Cron job configurado para sincronização automática
- [ ] Firewall configurado
- [ ] Backup automático configurado
- [ ] Monitoramento de logs configurado

---

## Suporte

Para questões ou problemas, consulte os logs ou abra uma issue no repositório do projeto.
