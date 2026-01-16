# Licitar Digital Partner Integration (FastAPI + Celery + Postgres + Redis + Vault)

Projeto completo para integrar com a Licitar Digital Partner API usando FastAPI, Celery, Postgres, Redis e HashiCorp Vault em modo dev.

## Visão geral

### Funcionalidades
- Webhook receiver para chat do pregoeiro (`POST /webhook/chat`) com validação opcional de token.
- Registro/listagem/remoção de webhooks na Licitar Digital via endpoints administrativos.
- Fallback de polling do chat via Celery com controle de rate limit (backoff automático em 429).
- Coleta de processos e lotes via API `/process`.
- Base para robô de lance em modo assistido (sugestão + confirmação humana + placeholder de envio).
- Logs estruturados e auditoria em `audit_logs`.

### Serviços
- FastAPI (app)
- Celery worker
- Celery beat
- Postgres
- Redis
- Vault (dev)

## Como rodar

### 1) Subir o ambiente
```bash
docker compose up --build
```

### 2) Configurar segredos no Vault
O projeto lê segredos do Vault em `secret/licitar`. O Vault está em modo dev e usa o token `root`.

```bash
# habilitar KV v2

docker compose exec vault vault secrets enable -path=secret kv-v2

# gravar segredos

docker compose exec vault vault kv put secret/licitar \
  clientId="SEU_CLIENT_ID" \
  clientSecret="SEU_CLIENT_SECRET" \
  base_url="https://app.licitardigital.com.br/api/v1/partner" \
  telegram_token="TOKEN_TELEGRAM" \
  telegram_chat_id="CHAT_ID"
```

> `telegram_token` e `telegram_chat_id` também podem ficar no `.env` se preferir.

### 3) Configurar `.env`
Crie um `.env` local baseado no `.env.example`.

```bash
cp .env.example .env
```

Se desejar validar o token do webhook:
```
INTERNAL_WEBHOOK_TOKEN=um_token_interno
```

### 4) Registrar webhook na Licitar
Use o endpoint administrativo da aplicação para registrar o webhook de chat:

```bash
curl -X POST http://localhost:8000/admin/webhooks/chat/register \
  -H "Content-Type: application/json" \
  -d '{
    "processId": "4891",
    "url": "https://<SEU_DOMINIO>/webhook/chat",
    "method": "POST",
    "headers": ["Authorization: Bearer <TOKEN_INTERNO_OPCIONAL>"]
  }'
```

### 5) Testar recebimento do webhook
```bash
curl -X POST http://localhost:8000/webhook/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN_INTERNO_OPCIONAL>" \
  -d '{
    "timestamp": "2024-01-01T12:00:00",
    "processId": "4891",
    "sender": "Pregoeiro",
    "message": "Mensagem de teste",
    "chatId": "98765"
  }'
```

### 6) Polling fallback
O Celery beat executa a tarefa `poll_all_chats` a cada 60s. Para forçar manualmente:

```bash
docker compose exec worker celery -A app.tasks.celery_app call app.tasks.poll_all_chats
```

### 7) Sincronização de processos
O Celery beat executa a tarefa `sync_processes` a cada 5 minutos. Para forçar:

```bash
docker compose exec worker celery -A app.tasks.celery_app call app.tasks.sync_processes
```

## Endpoints principais

### Webhook receiver
`POST /webhook/chat`

Salva a mensagem no banco, registra auditoria e envia alerta ao Telegram.

### Administração de webhooks
- `POST /admin/webhooks/chat/register`
- `GET /admin/webhooks/chat`
- `DELETE /admin/webhooks/chat/{webhook_id}`

### Robô de lance (modo assistido)
- `POST /api/bids/suggest`
- `POST /api/bids/{id}/confirm`

> O envio real do lance está como placeholder em `app/services/bids.py`. Quando o endpoint oficial estiver disponível, substitua o conteúdo de `send_bid_placeholder`.

## Modelagem de dados
Tabelas principais:
- `messages`
- `processes`
- `lots_items`
- `webhooks`
- `bid_suggestions`
- `audit_logs`
- `chat_cursors`

## Observações importantes
- Rate limit (HTTP 429) é tratado no client com backoff exponencial.
- Mensagens de chat evitam duplicação via `chat_id` único.
