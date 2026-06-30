# Cloud OpenAI Semantic Coding Agent

A simple terminal-based coding agent that uses a cloud OpenAI model/API to create, explain, and modify code files inside a selected workspace folder.

This version is designed for semantic understanding instead of fixed command examples. The user can write naturally in English, Arabic, Egyptian Arabic, mixed Arabic/English, or English technical words written phonetically in Arabic letters. The model infers the intent from context and converts the request into a safe structured action.

The agent remains intentionally simple for Task #1. It is not a multi-agent system, does not use RAG, and does not store memory.

## Features

- Runs from the terminal.
- Asks for a workspace folder before any file operation.
- Restricts file access to the selected workspace only.
- Uses OpenAI cloud API through an API key.
- Keeps the API key outside the source code.
- Creates new code files from natural-language requests.
- Chooses a suitable filename and extension.
- Reads and explains existing code files.
- Modifies existing code files.
- Creates a backup before modifying any file.
- Understands Arabic, Egyptian Arabic, mixed phrasing, misspellings, and phonetic technical terms from context.
- Prints clear error messages.

## Project Structure

```text
cloud_openai_coding_agent_natural_semantic/
├── agent.py
├── requirements.txt
├── README.md
├── MODEL_EXPLANATION.md
├── .env.example
└── .gitignore
```

## Setup

### 1. Create and activate a virtual environment

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install requirements

```bash
pip install -r requirements.txt
```

### 3. Create `.env`

Copy `.env.example` to `.env`:

Windows:

```bash
copy .env.example .env
```

macOS / Linux:

```bash
cp .env.example .env
```

Then edit `.env`:

```env
OPENAI_API_KEY=your_real_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

Do not upload `.env` to GitHub or submit it with your project.

## Run

```bash
python agent.py
```

If Arabic text appears incorrectly on Windows, run this first:

```bash
chcp 65001
```

Then run:

```bash
python agent.py
```

## Request Style

The agent is not limited to a fixed list of commands. It sends the raw user request to the OpenAI model as a semantic-understanding step. The model decides whether the request is to create, explain, modify, or reject as unclear.

Examples below are only usage samples, not stored command templates:

```text
Create a Python file that prints Hello World.
اعمل ملف بايثون يطبع Hello World
بص على main.py وقولي بيعمل ايه
في calculator.py خلي القسمة على صفر تطلع رسالة خطأ بدل ما البرنامج يقع
اعمل فانكشن تفتح فايل وبعدين تعمله كلوز
بعد ما تخلص الاتصال بالداتابيز اقفله
```

## How Semantic Understanding Works

The model returns a structured JSON object like:

```json
{
  "action": "modify",
  "target_file": "calculator.py",
  "programming_language": "Python",
  "task": "Modify calculator.py so division by zero shows an error message instead of crashing.",
  "user_language": "egyptian_arabic",
  "confidence": 0.96,
  "reason": "The user asks to change an existing file."
}
```

The Python program then validates the JSON and performs only one of these actions:

- create
- explain
- modify
- unclear

The model handles language understanding. The Python code handles safety and file operations.

## Safety Rules

- The agent asks for a workspace folder first.
- Absolute paths are rejected.
- `../` path traversal is rejected.
- Files outside the workspace cannot be accessed.
- The agent creates a backup before modifying any file.
- The agent only handles UTF-8 text files.
- If the request is unclear, the agent prints an error instead of guessing dangerously.

## Backup Format

Before modifying `app.py`, the agent creates a backup like:

```text
app.py.backup_20260630_213015
```

## Notes for Evaluation Meeting

Suggested explanation:

```text
The agent runs locally from the terminal, but the language model is cloud-based through OpenAI API. The API key is loaded from an environment variable, not hard-coded. The agent does not use a fixed command dictionary. It sends the user's natural request to the model, which converts English, Arabic, Egyptian Arabic, mixed phrasing, or phonetic technical terms into a structured JSON intent. The Python code validates the intent and safely performs create, explain, or modify operations only inside the selected workspace. Before modifying an existing file, it creates a backup copy.
```
