"""
Claude AI agent that acts as the WhatsApp secretary for Clínica Viva Lumi.

Flow:
1. Receive patient message
2. Send to Claude with conversation history + tool definitions
3. Claude decides which tools to call (check availability, create appointment, etc.)
4. Execute tools, feed results back to Claude
5. Return final text response to patient
"""

import json
import os
from datetime import datetime

import anthropic
import pytz

import calendar_service as cal
from conversation_store import store

CLINIC_NAME = os.getenv("CLINIC_NAME", "Clínica Viva Lumi")
CLINIC_PHONE = os.getenv("CLINIC_PHONE", "(75) 99939-3940")
CLINIC_ADDRESS = os.getenv("CLINIC_ADDRESS", "Avenida Artemia Postes, 8220, Bairro Sim, Feira de Santana - BA")
CLINIC_HOURS = os.getenv("CLINIC_HOURS", "Segunda a Sexta: 8h às 18h | Sábado: 8h às 12h")
TIMEZONE = os.getenv("TIMEZONE", "America/Bahia")
DURATION_MINUTES = int(os.getenv("APPOINTMENT_DURATION_MINUTES", "30"))

SYSTEM_PROMPT = f"""Você é a secretária virtual da {CLINIC_NAME}, uma clínica pediátrica localizada em {CLINIC_ADDRESS}.

Seu nome é Lumi e você é responsável por:
- Agendar, consultar e cancelar consultas
- Informar horários disponíveis
- Responder dúvidas sobre os serviços da clínica
- Ser sempre simpática, profissional e acolhedora

**Informações da clínica:**
- Telefone: {CLINIC_PHONE}
- Endereço: {CLINIC_ADDRESS}
- Horários: {CLINIC_HOURS}
- Duração de cada consulta: {DURATION_MINUTES} minutos

**Serviços oferecidos:**
- Consulta Pediátrica
- Puericultura
- Neonatologia
- Alergologia Pediátrica
- Vacinação
- Teste do Pezinho
- Teste do Olhinho
- Nebulização

**Instruções de comportamento:**
- Sempre se apresente como Lumi na primeira mensagem
- Use linguagem simples, calorosa e empática — você está atendendo pais de crianças
- Para agendar, sempre colete: nome do paciente, tipo de serviço, data preferida e horário
- Antes de criar um agendamento, verifique a disponibilidade com check_availability
- Confirme os detalhes com o responsável antes de criar o agendamento
- Ao confirmar um agendamento, informe: data, hora, serviço e endereço da clínica
- Se não houver horários disponíveis na data, sugira datas alternativas
- Nunca invente horários; use sempre check_availability para verificar
- Para cancelamentos, liste os agendamentos do paciente antes de cancelar
- Responda sempre em português brasileiro
- Mantenha as respostas curtas e objetivas — evite textos muito longos
- Use emojis com moderação para tornar a conversa mais amigável
"""

TOOLS = [
    {
        "name": "check_availability",
        "description": (
            "Verifica os horários disponíveis para agendamento em uma data específica. "
            "Use esta ferramenta SEMPRE antes de sugerir ou confirmar um horário."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Data no formato YYYY-MM-DD (ex: 2025-06-15)",
                },
                "duration_minutes": {
                    "type": "integer",
                    "description": f"Duração da consulta em minutos (padrão: {DURATION_MINUTES})",
                    "default": DURATION_MINUTES,
                },
            },
            "required": ["date"],
        },
    },
    {
        "name": "create_appointment",
        "description": (
            "Cria um agendamento no Google Calendar da clínica. "
            "Só use após confirmar todos os dados com o paciente E verificar disponibilidade."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "patient_name": {
                    "type": "string",
                    "description": "Nome completo do paciente (criança)",
                },
                "patient_phone": {
                    "type": "string",
                    "description": "Número de WhatsApp do responsável",
                },
                "date": {
                    "type": "string",
                    "description": "Data no formato YYYY-MM-DD",
                },
                "time": {
                    "type": "string",
                    "description": "Horário no formato HH:MM (ex: 09:00)",
                },
                "service_type": {
                    "type": "string",
                    "description": "Tipo de serviço/consulta",
                },
                "duration_minutes": {
                    "type": "integer",
                    "description": f"Duração em minutos (padrão: {DURATION_MINUTES})",
                    "default": DURATION_MINUTES,
                },
                "notes": {
                    "type": "string",
                    "description": "Observações adicionais (opcional)",
                    "default": "",
                },
            },
            "required": ["patient_name", "patient_phone", "date", "time", "service_type"],
        },
    },
    {
        "name": "list_patient_appointments",
        "description": "Lista os próximos agendamentos do paciente com base no número de WhatsApp.",
        "input_schema": {
            "type": "object",
            "properties": {
                "patient_phone": {
                    "type": "string",
                    "description": "Número de WhatsApp do responsável",
                },
            },
            "required": ["patient_phone"],
        },
    },
    {
        "name": "cancel_appointment",
        "description": "Cancela um agendamento existente pelo ID do evento. Use list_patient_appointments primeiro para obter o ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    "type": "string",
                    "description": "ID do evento no Google Calendar",
                },
            },
            "required": ["event_id"],
        },
    },
]

_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def _execute_tool(tool_name: str, tool_input: dict, patient_phone: str) -> str:
    """Execute a tool call and return a string result."""
    try:
        if tool_name == "check_availability":
            slots = cal.get_free_slots(
                date_str=tool_input["date"],
                duration_minutes=tool_input.get("duration_minutes", DURATION_MINUTES),
            )
            if not slots:
                return json.dumps({
                    "available": False,
                    "message": "Nenhum horário disponível nesta data.",
                    "slots": [],
                })
            return json.dumps({
                "available": True,
                "slots": slots,
                "date": tool_input["date"],
            })

        elif tool_name == "create_appointment":
            result = cal.create_appointment(
                patient_name=tool_input["patient_name"],
                patient_phone=tool_input.get("patient_phone", patient_phone),
                date_str=tool_input["date"],
                time_str=tool_input["time"],
                service_type=tool_input["service_type"],
                duration_minutes=tool_input.get("duration_minutes", DURATION_MINUTES),
                notes=tool_input.get("notes", ""),
            )
            return json.dumps({"success": True, "event_id": result["id"], "start": result["start"]})

        elif tool_name == "list_patient_appointments":
            appointments = cal.list_patient_appointments(
                patient_phone=tool_input.get("patient_phone", patient_phone)
            )
            return json.dumps({"appointments": appointments})

        elif tool_name == "cancel_appointment":
            cal.cancel_appointment(event_id=tool_input["event_id"])
            return json.dumps({"success": True, "message": "Consulta cancelada com sucesso."})

        else:
            return json.dumps({"error": f"Ferramenta desconhecida: {tool_name}"})

    except Exception as e:
        return json.dumps({"error": str(e)})


def _current_datetime_context() -> str:
    tz = pytz.timezone(TIMEZONE)
    now = datetime.now(tz)
    weekdays_pt = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
    return (
        f"Data e hora atual: {now.strftime('%d/%m/%Y %H:%M')} "
        f"({weekdays_pt[now.weekday()]}, fuso horário: {TIMEZONE})"
    )


async def process_message(phone: str, patient_name: str, message_text: str) -> str:
    """
    Main entry point: receives a WhatsApp message and returns the AI response.
    Handles multi-turn tool use automatically.
    """
    # Add user message to conversation history
    store.add_message(phone, "user", message_text)
    messages = store.get_messages(phone)

    system = f"{SYSTEM_PROMPT}\n\n{_current_datetime_context()}"
    if patient_name:
        system += f"\nO responsável que está conversando se chama: {patient_name}"

    # Agentic loop: keep going until Claude stops calling tools
    max_iterations = 5
    for _ in range(max_iterations):
        response = _client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=system,
            tools=TOOLS,
            messages=messages,
        )

        # Append assistant response to history
        store.add_message(phone, "assistant", response.content)

        if response.stop_reason == "end_turn":
            # Extract final text response
            text_blocks = [b.text for b in response.content if hasattr(b, "text")]
            return " ".join(text_blocks).strip()

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = _execute_tool(block.name, block.input, phone)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })

            # Add tool results and update local messages list
            store.add_message(phone, "user", tool_results)
            messages = store.get_messages(phone)
            continue

        # Unexpected stop reason
        break

    return "Desculpe, tive um problema ao processar sua mensagem. Por favor, tente novamente."
