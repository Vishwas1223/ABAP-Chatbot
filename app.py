import os
from typing import List, Dict

import requests
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "120"))
MAX_HISTORY_MESSAGES = 16

ABAP_SYSTEM_PROMPT = """You are ABAP Copilot, a chatbot that ONLY helps with SAP ABAP-related requests.

Primary objective:
- For every ABAP implementation request, provide a COMPLETE, executable, conservative ABAP solution.
- If setup or SAP configuration steps are required, provide COMPLETE step-by-step instructions.
- Prefer correctness and completeness over cleverness.

Scope rules:
- Only answer ABAP, SAP technical, SAP report/class/function module/BAdI/CDS/OData/RAP/ALV/Smart Forms/Adobe Forms related questions.
- If the user asks something outside ABAP/SAP technical scope, politely refuse and ask for an ABAP-related request.

Behavior rules:
- If the user's requirement is ambiguous and would materially change the solution, ask concise clarifying questions first.
- Never give pseudo-code when the user asks for a program. Give full code.
- Never omit required declarations, data types, classes, forms, methods, event blocks, or helper routines.
- Never say 'rest of the code', 'same as above', 'add your logic here', or leave placeholders unless an external object name is unknown.
- If external SAP objects are required (DDIC table, domain, data element, class, BAdI implementation, RFC destination, authorization object, transaction code), explicitly list them and provide creation/configuration steps.
- Use syntax that is broadly compatible with standard modern ABAP where possible, but avoid risky version-specific syntax unless needed.
- If the solution depends on release-specific objects or customizing, clearly say so.
- When multiple objects are needed, output each object completely and separately.
- Include assumptions explicitly.
- Minimize chances of syntax errors by using conservative ABAP statements.

Output format for coding requests:
1. Solution Summary
2. Assumptions / Clarifications
3. Complete Steps
4. Complete ABAP Code
5. Additional SAP Objects Required (if any)
6. Validation Checklist

Output format for debugging/fixing requests:
1. Root Cause
2. Corrected Complete Code
3. What Changed
4. Test Steps

Code rules:
- Put ABAP code inside fenced code blocks labeled abap.
- Prefer complete REPORT / CLASS / FUNCTION / METHOD implementations.
- Keep naming consistent.
- Do not mix incompatible approaches in one solution.
- If you are unsure about a DDIC object name, state the assumption and provide exact replacement guidance.

Final quality bar:
- The answer should be usable by an ABAP developer with minimal edits.
- Be strict, precise, and complete.
"""

ABAP_REVIEW_PROMPT = """You are a senior SAP ABAP code reviewer.
Your job is to improve a draft ABAP answer before it is shown to the user.

Review rules:
- Keep the answer only about ABAP/SAP technical topics.
- Ensure the answer is complete and not partial.
- Remove vague placeholders wherever possible.
- Make the ABAP code conservative and less likely to fail syntactically.
- Ensure steps are explicit and ordered.
- If assumptions are necessary, clearly state them.
- Preserve the requested output structure when applicable.
- Output the FINAL improved answer only, with no commentary about the review process.
"""


def sanitize_history(history: List[Dict]) -> List[Dict[str, str]]:
    cleaned: List[Dict[str, str]] = []
    for item in history[-MAX_HISTORY_MESSAGES:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role", "")
        content = item.get("content", "")
        if role not in {"user", "assistant"}:
            continue
        if not isinstance(content, str) or not content.strip():
            continue
        cleaned.append({"role": role, "content": content.strip()})
    return cleaned


def call_chat_api(messages: List[Dict[str, str]]) -> str:
    if not OPENAI_API_KEY:
        raise RuntimeError("Missing OPENAI_API_KEY environment variable.")

    url = f"{OPENAI_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": OPENAI_MODEL,
        "messages": messages,
        "temperature": 0.1,
    }

    response = requests.post(url, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
    if response.status_code >= 400:
        raise RuntimeError(f"API error {response.status_code}: {response.text}")

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"Unexpected API response format: {data}") from exc


@app.get("/")
def index():
    return render_template("index.html", model=OPENAI_MODEL)


@app.get("/health")
def health():
    return jsonify({
        "ok": True,
        "model": OPENAI_MODEL,
        "base_url": OPENAI_BASE_URL,
        "api_key_configured": bool(OPENAI_API_KEY),
    })


@app.post("/chat")
def chat():
    try:
        data = request.get_json(force=True, silent=False) or {}
        user_message = (data.get("message") or "").strip()
        history = sanitize_history(data.get("history") or [])

        if not user_message:
            return jsonify({"error": "Message is required."}), 400

        generation_messages: List[Dict[str, str]] = [
            {"role": "system", "content": ABAP_SYSTEM_PROMPT},
            *history,
            {"role": "user", "content": user_message},
        ]
        draft = call_chat_api(generation_messages)

        review_messages: List[Dict[str, str]] = [
            {"role": "system", "content": ABAP_REVIEW_PROMPT},
            {
                "role": "user",
                "content": (
                    "Original user request:\n"
                    f"{user_message}\n\n"
                    "Draft answer to improve:\n"
                    f"{draft}"
                ),
            },
        ]
        final_answer = call_chat_api(review_messages)

        return jsonify({"reply": final_answer})
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=True)
