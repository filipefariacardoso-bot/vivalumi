"""
WhatsApp service — supports Z-API (primary) and Evolution API (fallback).
Set WHATSAPP_PROVIDER=zapi or evolution in your .env.
"""

import os
import httpx

PROVIDER = os.getenv("WHATSAPP_PROVIDER", "zapi").lower()
TIMEOUT = 20.0

# ── Z-API settings ────────────────────────────────────────────────────────────
# Z-API base URL: https://api.z-api.io/instances/{instance_id}/token/{token}
ZAPI_INSTANCE_ID = os.getenv("ZAPI_INSTANCE_ID", "")
ZAPI_TOKEN = os.getenv("ZAPI_TOKEN", "")
ZAPI_CLIENT_TOKEN = os.getenv("ZAPI_CLIENT_TOKEN", "")  # Security token (optional)
ZAPI_BASE = f"https://api.z-api.io/instances/{ZAPI_INSTANCE_ID}/token/{ZAPI_TOKEN}"

# ── Evolution API settings ────────────────────────────────────────────────────
EVOLUTION_URL = os.getenv("EVOLUTION_API_URL", "").rstrip("/")
EVOLUTION_KEY = os.getenv("EVOLUTION_API_KEY", "")
EVOLUTION_INSTANCE = os.getenv("EVOLUTION_INSTANCE", "")
EVOLUTION_HEADERS = {"apikey": EVOLUTION_KEY, "Content-Type": "application/json"}


def _normalise_phone(phone: str) -> str:
    """Return digits only, no @s.whatsapp.net."""
    return "".join(c for c in phone if c.isdigit())


# ── Z-API implementation ──────────────────────────────────────────────────────

async def _zapi_send_text(phone: str, text: str) -> bool:
    phone = _normalise_phone(phone)
    url = f"{ZAPI_BASE}/send-text"
    headers = {"Content-Type": "application/json"}
    if ZAPI_CLIENT_TOKEN:
        headers["Client-Token"] = ZAPI_CLIENT_TOKEN
    payload = {"phone": phone, "message": text}
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        r = await client.post(url, json=payload, headers=headers)
        r.raise_for_status()
    return True


async def _zapi_send_typing(phone: str, duration_ms: int = 2000) -> None:
    phone = _normalise_phone(phone)
    url = f"{ZAPI_BASE}/presence"
    headers = {"Content-Type": "application/json"}
    if ZAPI_CLIENT_TOKEN:
        headers["Client-Token"] = ZAPI_CLIENT_TOKEN
    payload = {"phone": phone, "composing": True, "duration": duration_ms // 1000}
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            await client.post(url, json=payload, headers=headers)
        except Exception:
            pass


async def _zapi_mark_as_read(phone: str, message_id: str) -> None:
    phone = _normalise_phone(phone)
    url = f"{ZAPI_BASE}/read-message"
    headers = {"Content-Type": "application/json"}
    if ZAPI_CLIENT_TOKEN:
        headers["Client-Token"] = ZAPI_CLIENT_TOKEN
    payload = {"phone": phone, "messageId": message_id}
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            await client.post(url, json=payload, headers=headers)
        except Exception:
            pass


# ── Evolution API implementation ──────────────────────────────────────────────

async def _evolution_send_text(phone: str, text: str) -> bool:
    digits = _normalise_phone(phone)
    jid = f"{digits}@s.whatsapp.net"
    url = f"{EVOLUTION_URL}/message/sendText/{EVOLUTION_INSTANCE}"
    payload = {"number": jid, "text": text, "delay": 500}
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        r = await client.post(url, json=payload, headers=EVOLUTION_HEADERS)
        r.raise_for_status()
    return True


async def _evolution_send_typing(phone: str, duration_ms: int = 2000) -> None:
    digits = _normalise_phone(phone)
    jid = f"{digits}@s.whatsapp.net"
    url = f"{EVOLUTION_URL}/chat/presence/{EVOLUTION_INSTANCE}"
    payload = {"number": jid, "options": {"delay": duration_ms, "presence": "composing"}}
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            await client.post(url, json=payload, headers=EVOLUTION_HEADERS)
        except Exception:
            pass


async def _evolution_mark_as_read(phone: str, message_id: str) -> None:
    digits = _normalise_phone(phone)
    jid = f"{digits}@s.whatsapp.net"
    url = f"{EVOLUTION_URL}/message/markMessageAsRead/{EVOLUTION_INSTANCE}"
    payload = {"readMessages": [{"remoteJid": jid, "id": message_id, "fromMe": False}]}
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            await client.post(url, json=payload, headers=EVOLUTION_HEADERS)
        except Exception:
            pass


# ── Public API (auto-selects provider) ───────────────────────────────────────

async def send_text(phone: str, text: str) -> bool:
    if PROVIDER == "zapi":
        return await _zapi_send_text(phone, text)
    return await _evolution_send_text(phone, text)


async def send_typing(phone: str, duration_ms: int = 2000) -> None:
    if PROVIDER == "zapi":
        await _zapi_send_typing(phone, duration_ms)
    else:
        await _evolution_send_typing(phone, duration_ms)


async def mark_as_read(phone: str, message_id: str) -> None:
    if PROVIDER == "zapi":
        await _zapi_mark_as_read(phone, message_id)
    else:
        await _evolution_mark_as_read(phone, message_id)
