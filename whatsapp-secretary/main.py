"""
FastAPI webhook server for the WhatsApp secretary.
Receives events from the WhatsApp provider (Z-API or Evolution API)
and dispatches them to the AI agent.
"""

import asyncio
import hashlib
import hmac
import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.responses import JSONResponse

import whatsapp_service as wa
from agent import process_message

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("secretary")

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
PROVIDER = os.getenv("WHATSAPP_PROVIDER", "zapi").lower()  # "zapi" or "evolution"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Secretária Viva Lumi iniciada | Provider: {PROVIDER}")
    yield
    logger.info("Secretária encerrada.")


app = FastAPI(
    title="Secretária WhatsApp – Viva Lumi",
    version="1.0.0",
    lifespan=lifespan,
)


# ── Signature validation ──────────────────────────────────────────────────────

def _validate_signature(body: bytes, signature_header: str) -> bool:
    if not WEBHOOK_SECRET:
        return True
    expected = hmac.new(
        WEBHOOK_SECRET.encode(), body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header.lstrip("sha256="))


# ── Message extraction helpers ────────────────────────────────────────────────

def _extract_zapi(payload: dict) -> tuple[str, str, str] | None:
    """
    Extract (phone, sender_name, text) from a Z-API webhook payload.
    Returns None if the message should be ignored.
    """
    # Ignore messages sent by the bot itself
    if payload.get("fromMe"):
        return None

    phone = payload.get("phone", "")
    if not phone:
        return None

    # Normalise: remove @s.whatsapp.net if present
    phone = phone.replace("@s.whatsapp.net", "").strip()

    sender_name = payload.get("senderName", "") or payload.get("pushName", "")

    # Support text messages only (ignore media for now)
    text = payload.get("text", {})
    if isinstance(text, dict):
        message_text = text.get("message", "")
    elif isinstance(text, str):
        message_text = text
    else:
        message_text = ""

    if not message_text:
        return None

    return phone, sender_name, message_text


def _extract_evolution(payload: dict) -> tuple[str, str, str] | None:
    """
    Extract (phone, sender_name, text) from an Evolution API webhook payload.
    Returns None if the message should be ignored.
    """
    data = payload.get("data", {})
    key = data.get("key", {})

    if key.get("fromMe"):
        return None

    remote_jid = key.get("remoteJid", "")
    if not remote_jid or "@g.us" in remote_jid:  # ignore group messages
        return None

    phone = remote_jid.replace("@s.whatsapp.net", "").strip()
    sender_name = data.get("pushName", "")

    message = data.get("message", {})
    message_text = (
        message.get("conversation")
        or message.get("extendedTextMessage", {}).get("text")
        or ""
    )

    if not message_text:
        return None

    return phone, sender_name, message_text


# ── Background task ───────────────────────────────────────────────────────────

async def _handle_message(phone: str, sender_name: str, message_text: str):
    logger.info(f"Mensagem de {phone} ({sender_name}): {message_text[:80]}")
    try:
        await wa.send_typing(phone, duration_ms=2000)
        reply = await process_message(phone, sender_name, message_text)
        await wa.send_text(phone, reply)
        logger.info(f"Resposta enviada para {phone}: {reply[:80]}")
    except Exception as e:
        logger.error(f"Erro ao processar mensagem de {phone}: {e}", exc_info=True)
        try:
            await wa.send_text(
                phone,
                "Desculpe, ocorreu um erro interno. Por favor, tente novamente em instantes. 🙏",
            )
        except Exception:
            pass


# ── Webhook endpoints ─────────────────────────────────────────────────────────

@app.post("/webhook/zapi")
async def webhook_zapi(request: Request, background_tasks: BackgroundTasks):
    """Webhook endpoint for Z-API."""
    body = await request.body()

    if WEBHOOK_SECRET:
        sig = request.headers.get("x-hub-signature-256", "")
        if not _validate_signature(body, sig):
            raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()
    extracted = _extract_zapi(payload)
    if extracted:
        phone, sender_name, message_text = extracted
        background_tasks.add_task(_handle_message, phone, sender_name, message_text)

    return JSONResponse({"ok": True})


@app.post("/webhook/evolution")
async def webhook_evolution(request: Request, background_tasks: BackgroundTasks):
    """Webhook endpoint for Evolution API."""
    body = await request.body()

    if WEBHOOK_SECRET:
        sig = request.headers.get("x-hub-signature-256", "")
        if not _validate_signature(body, sig):
            raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()
    event = payload.get("event", "")

    if event == "messages.upsert":
        extracted = _extract_evolution(payload)
        if extracted:
            phone, sender_name, message_text = extracted
            background_tasks.add_task(_handle_message, phone, sender_name, message_text)

    return JSONResponse({"ok": True})


@app.get("/health")
async def health():
    return {"status": "ok", "provider": PROVIDER}


@app.get("/")
async def root():
    return {"message": "Secretária WhatsApp – Viva Lumi está ativa! 🌟"}
