"""
Google Calendar integration via Service Account.

Setup:
1. Create a Service Account in Google Cloud Console
2. Enable Calendar API
3. Download the JSON key file and set GOOGLE_SERVICE_ACCOUNT_FILE
4. Share your Google Calendar with the service account email (Editor role)
"""

import os
from datetime import datetime, timedelta, time as dtime

import pytz
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/calendar"]

TIMEZONE = os.getenv("TIMEZONE", "America/Bahia")
CALENDAR_ID = os.getenv("GOOGLE_CALENDAR_ID", "primary")
SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "google-credentials.json")
DURATION_MINUTES = int(os.getenv("APPOINTMENT_DURATION_MINUTES", "30"))

WORK_START = os.getenv("WORK_START_TIME", "08:00")
WORK_END = os.getenv("WORK_END_TIME", "18:00")
SATURDAY_END = os.getenv("SATURDAY_END_TIME", "12:00")
MAX_ADVANCE_DAYS = int(os.getenv("MAX_ADVANCE_DAYS", "30"))


def _get_service():
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    return build("calendar", "v3", credentials=credentials, cache_discovery=False)


def _tz() -> pytz.BaseTzInfo:
    return pytz.timezone(TIMEZONE)


def _parse_time(t: str) -> dtime:
    h, m = t.split(":")
    return dtime(int(h), int(m))


def get_free_slots(date_str: str, duration_minutes: int = DURATION_MINUTES) -> list[str]:
    """
    Returns a list of available time slots (HH:MM) for the given date (YYYY-MM-DD).
    Checks existing calendar events and returns gaps.
    """
    tz = _tz()
    try:
        date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return []

    # No Sundays
    if date.weekday() == 6:
        return []

    # Block past dates
    today = datetime.now(tz).date()
    if date < today or date > today + timedelta(days=MAX_ADVANCE_DAYS):
        return []

    # Determine work hours for this day
    work_start = _parse_time(WORK_START)
    if date.weekday() == 5:  # Saturday
        work_end = _parse_time(SATURDAY_END)
    else:
        work_end = _parse_time(WORK_END)

    # Fetch existing events
    day_start = tz.localize(datetime.combine(date, work_start))
    day_end = tz.localize(datetime.combine(date, work_end))

    try:
        service = _get_service()
        events_result = (
            service.events()
            .list(
                calendarId=CALENDAR_ID,
                timeMin=day_start.isoformat(),
                timeMax=day_end.isoformat(),
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
        events = events_result.get("items", [])
    except HttpError as e:
        raise RuntimeError(f"Erro ao consultar agenda: {e}")

    # Build list of busy intervals
    busy: list[tuple[datetime, datetime]] = []
    for ev in events:
        start = ev["start"].get("dateTime")
        end = ev["end"].get("dateTime")
        if start and end:
            busy.append((
                datetime.fromisoformat(start).astimezone(tz),
                datetime.fromisoformat(end).astimezone(tz),
            ))

    # Generate candidate slots every `duration_minutes`
    slot_duration = timedelta(minutes=duration_minutes)
    free_slots = []
    cursor = day_start
    now = datetime.now(tz)

    while cursor + slot_duration <= day_end:
        # Skip slots in the past (with 15-min buffer)
        if cursor > now + timedelta(minutes=15):
            slot_end = cursor + slot_duration
            overlaps = any(
                b_start < slot_end and b_end > cursor
                for b_start, b_end in busy
            )
            if not overlaps:
                free_slots.append(cursor.strftime("%H:%M"))
        cursor += slot_duration

    return free_slots


def create_appointment(
    patient_name: str,
    patient_phone: str,
    date_str: str,
    time_str: str,
    service_type: str,
    duration_minutes: int = DURATION_MINUTES,
    notes: str = "",
) -> dict:
    """
    Creates a calendar event. Returns the created event dict with 'id' and 'htmlLink'.
    """
    tz = _tz()
    try:
        start_dt = tz.localize(
            datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        )
    except ValueError as e:
        raise ValueError(f"Data/hora inválida: {e}")

    end_dt = start_dt + timedelta(minutes=duration_minutes)

    description_parts = [f"Paciente: {patient_name}", f"WhatsApp: {patient_phone}"]
    if notes:
        description_parts.append(f"Observações: {notes}")

    event_body = {
        "summary": f"Consulta – {patient_name} ({service_type})",
        "description": "\n".join(description_parts),
        "start": {"dateTime": start_dt.isoformat(), "timeZone": TIMEZONE},
        "end": {"dateTime": end_dt.isoformat(), "timeZone": TIMEZONE},
        "reminders": {
            "useDefault": False,
            "overrides": [
                {"method": "popup", "minutes": 60},
                {"method": "popup", "minutes": 15},
            ],
        },
    }

    try:
        service = _get_service()
        created = service.events().insert(calendarId=CALENDAR_ID, body=event_body).execute()
        return {"id": created["id"], "link": created.get("htmlLink", ""), "start": start_dt.isoformat()}
    except HttpError as e:
        raise RuntimeError(f"Erro ao criar evento: {e}")


def list_patient_appointments(patient_phone: str, days_ahead: int = 60) -> list[dict]:
    """
    Returns upcoming appointments that mention the patient's phone number.
    """
    tz = _tz()
    now = datetime.now(tz)
    future = now + timedelta(days=days_ahead)

    try:
        service = _get_service()
        events_result = (
            service.events()
            .list(
                calendarId=CALENDAR_ID,
                timeMin=now.isoformat(),
                timeMax=future.isoformat(),
                singleEvents=True,
                orderBy="startTime",
                q=patient_phone,
            )
            .execute()
        )
        items = events_result.get("items", [])
    except HttpError as e:
        raise RuntimeError(f"Erro ao listar consultas: {e}")

    results = []
    for ev in items:
        start = ev["start"].get("dateTime", ev["start"].get("date", ""))
        results.append({
            "id": ev["id"],
            "summary": ev.get("summary", "Consulta"),
            "start": start,
            "description": ev.get("description", ""),
        })
    return results


def cancel_appointment(event_id: str) -> bool:
    """Cancels (deletes) an event by ID. Returns True on success."""
    try:
        service = _get_service()
        service.events().delete(calendarId=CALENDAR_ID, eventId=event_id).execute()
        return True
    except HttpError as e:
        raise RuntimeError(f"Erro ao cancelar consulta: {e}")
