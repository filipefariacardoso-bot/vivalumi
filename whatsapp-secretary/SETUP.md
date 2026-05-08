# Secretária WhatsApp – Viva Lumi: Guia de Configuração

## Visão Geral

```
Paciente (WhatsApp) → Z-API → Webhook (FastAPI) → Claude AI → Google Calendar
                                                              ↓
                                               Supabase (histórico)
```

---

## 1. Pré-requisitos

- Python 3.11+
- Conta Z-API ativa com instância conectada (QR Code)
- Projeto no Supabase
- Projeto no Google Cloud com Calendar API habilitada
- Chave de API da Anthropic (Claude)

---

## 2. Google Calendar – Service Account

### 2.1 Criar Service Account

1. Acesse [console.cloud.google.com](https://console.cloud.google.com)
2. Crie ou selecione um projeto
3. Vá em **APIs & Services → Library** e habilite a **Google Calendar API**
4. Vá em **APIs & Services → Credentials → Create Credentials → Service account**
5. Dê um nome (ex: `vivalumi-secretary`) e crie
6. Na lista de Service Accounts, clique na criada → **Keys → Add Key → JSON**
7. Salve o arquivo como `google-credentials.json` na pasta `whatsapp-secretary/`

### 2.2 Compartilhar o Calendar

1. Abra [calendar.google.com](https://calendar.google.com)
2. Ao lado da agenda desejada, clique em ⋮ → **Configurações e compartilhamento**
3. Em **Compartilhar com pessoas específicas**, adicione o e-mail da Service Account
   (formato: `nome@projeto.iam.gserviceaccount.com`)
4. Defina permissão como **Fazer mudanças nos eventos**
5. Copie o **ID da agenda** (aparece em "Integrar agenda") e use em `GOOGLE_CALENDAR_ID`

---

## 3. Supabase – Banco de Dados

1. Acesse [supabase.com](https://supabase.com) e abra seu projeto
2. Vá em **SQL Editor** e execute:

```sql
CREATE TABLE IF NOT EXISTS conversations (
    phone        TEXT PRIMARY KEY,
    messages     JSONB NOT NULL DEFAULT '[]',
    patient_name TEXT,
    updated_at   TIMESTAMPTZ DEFAULT NOW()
);

-- Índice para queries por data
CREATE INDEX IF NOT EXISTS idx_conversations_updated
    ON conversations (updated_at);
```

3. Vá em **Settings → API**:
   - Copie **Project URL** → `SUPABASE_URL`
   - Copie **service_role** key → `SUPABASE_SERVICE_KEY` ⚠️ (não use a anon key!)

---

## 4. Z-API – WhatsApp

1. Acesse [app.z-api.io](https://app.z-api.io) e abra sua instância
2. Escaneie o QR Code com o WhatsApp da clínica (se ainda não estiver conectado)
3. Vá em **Instância → Credenciais**:
   - `Instance ID` → `ZAPI_INSTANCE_ID`
   - `Token` → `ZAPI_TOKEN`
   - `Client-Token` (segurança) → `ZAPI_CLIENT_TOKEN`

### 4.1 Configurar Webhook no Z-API

1. No painel Z-API, vá em **Instância → Webhook**
2. Configure:
   - **URL**: `https://SEU-DOMINIO.railway.app/webhook/zapi`
   - **Mensagens recebidas**: ✅ habilitado
   - **Mensagens enviadas**: ❌ desabilitado (evita loop)

---

## 5. Configurar Variáveis de Ambiente

```bash
cp .env.example .env
# Edite o .env com suas credenciais
```

Variáveis obrigatórias:

| Variável | Descrição |
|---|---|
| `ANTHROPIC_API_KEY` | Chave da API Anthropic (Claude) |
| `ZAPI_INSTANCE_ID` | ID da instância Z-API |
| `ZAPI_TOKEN` | Token da instância Z-API |
| `SUPABASE_URL` | URL do projeto Supabase |
| `SUPABASE_SERVICE_KEY` | Service role key do Supabase |
| `GOOGLE_SERVICE_ACCOUNT_FILE` | Caminho do JSON da Service Account |
| `GOOGLE_CALENDAR_ID` | ID ou "primary" da agenda |

---

## 6. Rodar Localmente

```bash
cd whatsapp-secretary
pip install -r requirements.txt

# Copie o google-credentials.json para esta pasta
# Configure o .env

uvicorn main:app --reload --port 8000
```

Para expor localmente (testes com Z-API):
```bash
# Instale ngrok: https://ngrok.com
ngrok http 8000
# Use a URL https gerada como webhook no Z-API
```

Teste se está funcionando:
```bash
curl http://localhost:8000/health
# Resposta: {"status":"ok","provider":"zapi"}
```

---

## 7. Deploy no Railway

### 7.1 Subir o código

```bash
# Na pasta raiz do projeto (vivalumi/)
railway login
railway init
railway up
```

### 7.2 Configurar variáveis no Railway

No painel Railway → seu projeto → **Variables**, adicione todas as variáveis do `.env`.

Para o `google-credentials.json`, há duas opções:
- **Opção A (recomendada):** Cole o conteúdo do JSON como variável `GOOGLE_CREDENTIALS_JSON`
  e ajuste `calendar_service.py` para ler de `os.getenv("GOOGLE_CREDENTIALS_JSON")`
- **Opção B:** Use o Railway Volume para fazer upload do arquivo

### 7.3 Configurar o Webhook

Após o deploy, Railway fornece uma URL pública. Configure-a no Z-API:
```
https://SEU-APP.railway.app/webhook/zapi
```

---

## 8. Deploy no Render

1. Conecte seu repositório GitHub no [render.com](https://render.com)
2. Crie um **Web Service** apontando para a pasta `whatsapp-secretary/`
3. O `render.yaml` já está configurado
4. Adicione as variáveis de ambiente no painel do Render
5. Configure a URL pública no webhook do Z-API

---

## 9. Usar google-credentials.json em Variável de Ambiente

Para não subir o arquivo JSON no servidor, converta para base64:

```bash
base64 -w 0 google-credentials.json
```

Copie a string gerada e salve como variável `GOOGLE_CREDENTIALS_B64`.

Depois, adicione ao início de `calendar_service.py`:

```python
import base64, json, tempfile, os

_creds_b64 = os.getenv("GOOGLE_CREDENTIALS_B64", "")
if _creds_b64:
    _data = base64.b64decode(_creds_b64)
    _tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
    _tmp.write(_data)
    _tmp.flush()
    os.environ.setdefault("GOOGLE_SERVICE_ACCOUNT_FILE", _tmp.name)
```

---

## 10. Exemplo de Conversa

```
Paciente: Oi, quero marcar uma consulta pediátrica

Lumi: Olá! 😊 Sou a Lumi, secretária virtual da Clínica Viva Lumi.
       Fico feliz em ajudar! Para agendar a consulta pediátrica, 
       poderia me informar:
       1. Nome da criança
       2. Data preferida

Paciente: João Silva, dia 20/05

Lumi: Ótimo! Vou verificar os horários disponíveis para o dia 20/05...
       Encontrei os seguintes horários:
       🕗 08:00 | 🕗 08:30 | 🕙 10:00 | 🕙 10:30 | 🕑 14:00

       Qual horário fica melhor para vocês?

Paciente: 10h

Lumi: Perfeito! Vou confirmar o agendamento:
       ✅ Paciente: João Silva
       📅 Data: 20/05/2025 às 10:00
       🩺 Serviço: Consulta Pediátrica
       📍 Clínica Viva Lumi – Av. Artemia Postes, 8220, Feira de Santana

       Posso confirmar?

Paciente: Sim!

Lumi: Agendamento confirmado! 🎉
       Até lá, qualquer dúvida pode me chamar aqui. Até logo! 👋
```

---

## 11. Personalização

- **Prompt do agente**: edite a variável `SYSTEM_PROMPT` em `agent.py`
- **Serviços da clínica**: atualize a lista em `SYSTEM_PROMPT`
- **Duração das consultas**: ajuste `APPOINTMENT_DURATION_MINUTES` no `.env`
- **Horário de funcionamento**: ajuste `WORK_START_TIME`, `WORK_END_TIME`, `SATURDAY_END_TIME`
- **Modelo de IA**: em `agent.py`, troque `claude-sonnet-4-6` por outro modelo se desejar

---

## 12. Troubleshooting

| Problema | Solução |
|---|---|
| Bot não responde | Verifique logs do servidor e se o webhook está configurado corretamente |
| "Erro ao consultar agenda" | Confirme que o Calendar foi compartilhado com a Service Account |
| "Nenhum horário disponível" | Verifique fuso horário (`TIMEZONE`) e horários de funcionamento |
| Supabase: erro 401 | Use a `service_role` key, não a `anon` key |
| Z-API: erro 401 | Confirme `ZAPI_INSTANCE_ID`, `ZAPI_TOKEN` e `ZAPI_CLIENT_TOKEN` |
