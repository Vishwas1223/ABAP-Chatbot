# ABAP Copilot - ABAP-Only Chatbot

A complete web chatbot specialized for SAP ABAP program generation.

## What it does
- Accepts user requests for ABAP development
- Restricts answers to ABAP / SAP technical topics
- Tries to return:
  - complete ABAP program/code
  - complete implementation steps
  - assumptions
  - SAP objects required
  - validation checklist
- Uses a second review pass to improve the first draft before sending it back

## Project files
- `app.py` - Flask backend
- `templates/index.html` - Chat UI
- `requirements.txt` - Python dependencies
- `.env.example` - Environment variable example

## Prerequisites
- Python 3.10+
- An OpenAI-compatible API key and endpoint

## Setup
1. Create a virtual environment:
   ```bash
   python -m venv .venv
   ```
2. Activate it:
   - Windows:
     ```bash
     .venv\Scripts\activate
     ```
   - Linux/macOS:
     ```bash
     source .venv/bin/activate
     ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set environment variables.
   - Linux/macOS:
     ```bash
     export OPENAI_API_KEY='your_api_key_here'
     export OPENAI_BASE_URL='https://api.openai.com/v1'
     export OPENAI_MODEL='gpt-4.1-mini'
     export FLASK_SECRET_KEY='change-me'
     ```
   - Windows PowerShell:
     ```powershell
     $env:OPENAI_API_KEY='your_api_key_here'
     $env:OPENAI_BASE_URL='https://api.openai.com/v1'
     $env:OPENAI_MODEL='gpt-4.1-mini'
     $env:FLASK_SECRET_KEY='change-me'
     ```

## Run
```bash
python app.py
```

Open:
- `http://127.0.0.1:5000`

## Health check
Open:
- `http://127.0.0.1:5000/health`

## How the chatbot is tuned
The backend injects a strict ABAP system prompt that tells the model to:
- answer only ABAP/SAP technical questions
- ask clarifying questions when needed
- provide complete ABAP code instead of pseudo-code
- include implementation steps
- list required DDIC/customizing objects
- include a validation checklist

Then the backend sends the draft to a second review prompt to improve completeness and reduce syntax-risk.

## Important note
No chatbot can guarantee 100% error-free ABAP for every SAP release and custom landscape, because syntax and object availability vary by system/version/customizing. This project is designed to reduce errors and produce much more complete ABAP answers, but you should still test in your SAP system.

## Recommended usage prompt examples
- Create a complete ABAP report using ALV Grid for BKPF and BSEG with selection screen.
- Write a full ABAP BAdI implementation for ME_PROCESS_PO_CUST to validate PO quantity.
- Generate a complete RAP BO example with CDS, behavior definition, and service binding.
- Fix this ABAP dump and return corrected complete code.

## Optional improvements
- Add syntax review rules for your SAP release
- Add login/authentication
- Store chat history in a database
- Add export to text or markdown
- Add organization-specific ABAP coding standards
