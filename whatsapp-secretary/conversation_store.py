"""
Conversation store backed by Supabase (PostgreSQL).
Falls back to in-memory store if SUPABASE_URL is not configured.

Supabase table required (run once in Supabase SQL editor):

    CREATE TABLE IF NOT EXISTS conversations (
        phone       TEXT PRIMARY KEY,
        messages    JSONB NOT NULL DEFAULT '[]',
        patient_name TEXT,
        updated_at  TIMESTAMPTZ DEFAULT NOW()
    );

    -- Auto-delete conversations idle for more than 24h (optional):
    -- Use a Supabase scheduled function or pg_cron for cleanup.
"""

import json
import os
import time
from typing import Optional

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")  # Use service role key (bypasses RLS)

MAX_MESSAGES = 20  # Keep last N messages to control Claude context size

# ── Supabase REST client (lightweight, no extra SDK needed) ───────────────────

import httpx

_SUPABASE_HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation",
}


def _supabase_get(phone: str) -> Optional[dict]:
    url = f"{SUPABASE_URL}/rest/v1/conversations?phone=eq.{phone}&select=*"
    r = httpx.get(url, headers=_SUPABASE_HEADERS, timeout=10)
    r.raise_for_status()
    rows = r.json()
    return rows[0] if rows else None


def _supabase_upsert(phone: str, messages: list, patient_name: Optional[str]) -> None:
    url = f"{SUPABASE_URL}/rest/v1/conversations"
    payload = {
        "phone": phone,
        "messages": messages,
        "patient_name": patient_name,
        "updated_at": "now()",
    }
    headers = {**_SUPABASE_HEADERS, "Prefer": "resolution=merge-duplicates,return=minimal"}
    r = httpx.post(url, json=payload, headers=headers, timeout=10)
    r.raise_for_status()


# ── In-memory fallback ────────────────────────────────────────────────────────

_memory: dict[str, dict] = {}
CONVERSATION_TTL = 3600


def _mem_expire(phone: str) -> None:
    entry = _memory.get(phone)
    if entry and (time.time() - entry.get("last_activity", 0)) > CONVERSATION_TTL:
        del _memory[phone]


# ── Public API ────────────────────────────────────────────────────────────────

def _use_supabase() -> bool:
    return bool(SUPABASE_URL and SUPABASE_KEY)


class ConversationStore:

    def get_messages(self, phone: str) -> list[dict]:
        if _use_supabase():
            row = _supabase_get(phone)
            return row["messages"] if row else []
        _mem_expire(phone)
        return list(_memory.get(phone, {}).get("messages", []))

    def add_message(self, phone: str, role: str, content) -> None:
        messages = self.get_messages(phone)
        messages.append({"role": role, "content": content})
        # Trim to last MAX_MESSAGES
        if len(messages) > MAX_MESSAGES:
            messages = messages[-MAX_MESSAGES:]

        if _use_supabase():
            patient_name = self.get_patient_name(phone)
            _supabase_upsert(phone, messages, patient_name)
        else:
            if phone not in _memory:
                _memory[phone] = {"messages": [], "last_activity": time.time()}
            _memory[phone]["messages"] = messages
            _memory[phone]["last_activity"] = time.time()

    def get_patient_name(self, phone: str) -> Optional[str]:
        if _use_supabase():
            row = _supabase_get(phone)
            return row.get("patient_name") if row else None
        return _memory.get(phone, {}).get("patient_name")

    def set_patient_name(self, phone: str, name: str) -> None:
        if _use_supabase():
            messages = self.get_messages(phone)
            _supabase_upsert(phone, messages, name)
        else:
            if phone not in _memory:
                _memory[phone] = {"messages": [], "last_activity": time.time()}
            _memory[phone]["patient_name"] = name

    def reset(self, phone: str) -> None:
        if _use_supabase():
            url = f"{SUPABASE_URL}/rest/v1/conversations?phone=eq.{phone}"
            httpx.delete(url, headers=_SUPABASE_HEADERS, timeout=10)
        else:
            _memory.pop(phone, None)


store = ConversationStore()
