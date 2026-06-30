"""
Cloud OpenAI Natural-Language Coding Agent

A simple terminal-based coding agent that can create, explain, and modify code files
inside one selected workspace folder.

This version focuses on stronger natural-language understanding:
- English
- Modern Standard Arabic
- Egyptian Arabic / colloquial phrasing
- Mixed Arabic-English requests
- English technical words written phonetically in Arabic letters without relying on a fixed dictionary

The implementation stays intentionally simple for Task #1:
- One terminal agent
- One selected workspace
- No memory, no RAG, no multi-agent workflow
- Cloud model/API through OpenAI
- API key loaded from .env or environment variable
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None


DEFAULT_MODEL = "gpt-4o-mini"
MAX_FILE_CHARS = 80_000
LOW_CONFIDENCE_THRESHOLD = 0.55


class AgentError(Exception):
    """Expected application-level error shown clearly to the user."""


def configure_terminal_encoding() -> None:
    """Make Arabic input/output safer on Windows terminals that support UTF-8."""
    if os.name == "nt":
        try:
            os.system("chcp 65001 >nul")
        except Exception:
            pass

    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except Exception:
                pass


def print_header() -> None:
    print("\nCloud OpenAI Natural-Language Coding Agent")
    print("Write naturally in English, Arabic, Egyptian Arabic, mixed Arabic/English, or English words written in Arabic letters.")
    print("Type 'exit' / 'خروج' to quit.")
    print("Examples:")
    print("- Create a Python file that prints Hello World")
    print("- Explain main.py")
    print("- Modify app.py and add input validation")
    print("- اعمل ملف بايثون يطبع Hello World")
    print("- عايز صفحة HTML فيها عنوان وزرار")
    print("- بص على main.py وقولي بيعمل ايه")
    print("- ظبط app.py وخليه يتعامل مع الأخطاء")
    print("- في calculator.py خلي القسمة على صفر تطلع رسالة خطأ")
    print("- اعمل فانكشن تفتح فايل وبعدين تعمله كلوز\n")


def load_environment() -> None:
    if load_dotenv is not None:
        load_dotenv()


def get_client() -> OpenAI:
    if OpenAI is None:
        raise AgentError("The 'openai' package is not installed. Run: pip install -r requirements.txt")

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise AgentError(
            "OPENAI_API_KEY is missing. Create a .env file or set OPENAI_API_KEY as an environment variable."
        )

    return OpenAI(api_key=api_key, timeout=60.0)


def ask_for_workspace() -> Path:
    raw_path = input("Enter workspace folder path: ").strip().strip('"')
    if not raw_path:
        raise AgentError("Workspace path cannot be empty.")

    workspace = Path(raw_path).expanduser().resolve()
    if not workspace.exists():
        raise AgentError(f"Workspace folder does not exist: {workspace}")
    if not workspace.is_dir():
        raise AgentError(f"Workspace path is not a folder: {workspace}")

    return workspace


def resolve_inside_workspace(workspace: Path, relative_path: str) -> Path:
    if not relative_path or not relative_path.strip():
        raise AgentError("File path is missing.")

    candidate = Path(relative_path.strip().strip('"'))
    if candidate.is_absolute():
        raise AgentError("Absolute paths are not allowed. Use a relative path inside the workspace.")

    resolved = (workspace / candidate).resolve()

    try:
        resolved.relative_to(workspace)
    except ValueError as exc:
        raise AgentError("Access denied: file path is outside the selected workspace.") from exc

    return resolved


def read_text_file(path: Path) -> str:
    if not path.exists():
        raise AgentError(f"File does not exist: {path.name}")
    if not path.is_file():
        raise AgentError(f"Path is not a file: {path.name}")

    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise AgentError("Could not read the file as UTF-8 text. This agent only handles text code files.") from exc

    if len(text) > MAX_FILE_CHARS:
        raise AgentError("File is too large for this simple version of the agent.")

    return text


def write_text_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def create_backup(path: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = path.with_name(f"{path.name}.backup_{timestamp}")
    shutil.copy2(path, backup_path)
    return backup_path


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path

    stem = path.stem
    suffix = path.suffix
    parent = path.parent

    for index in range(1, 1000):
        candidate = parent / f"{stem}_{index}{suffix}"
        if not candidate.exists():
            return candidate

    raise AgentError("Could not create a unique file name.")


def response_to_text(response: Any) -> str:
    direct = getattr(response, "output_text", None)
    if isinstance(direct, str) and direct.strip():
        return direct.strip()

    chunks: list[str] = []
    for item in getattr(response, "output", []) or []:
        for content in getattr(item, "content", []) or []:
            text = getattr(content, "text", None)
            if isinstance(text, str):
                chunks.append(text)

    combined = "\n".join(chunks).strip()
    if not combined:
        raise AgentError("The model returned an empty response.")
    return combined


def call_model(client: OpenAI, instructions: str, user_input: str, *, json_mode: bool = False) -> str:
    model = os.getenv("OPENAI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL

    request_args: dict[str, Any] = {
        "model": model,
        "instructions": instructions,
        "input": user_input,
    }

    if json_mode:
        request_args["text"] = {"format": {"type": "json_object"}}

    try:
        response = client.responses.create(**request_args)
    except Exception as exc:
        raise AgentError(f"Model/API error: {exc}") from exc

    return response_to_text(response)


def strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json|python|javascript|html|cpp|c\+\+|java|css|text)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def parse_json_object(text: str) -> dict[str, Any]:
    cleaned = strip_code_fences(text)

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise AgentError("The model returned invalid JSON.")
        try:
            parsed = json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError as exc:
            raise AgentError("The model returned invalid JSON.") from exc

    if not isinstance(parsed, dict):
        raise AgentError("The model JSON response must be an object.")
    return parsed


def normalize_null(value: Any) -> Any:
    if value in {"", "null", "None", "none", "NULL"}:
        return None
    return value


def clamp_confidence(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(1.0, number))


def understand_request(client: OpenAI, request: str) -> dict[str, Any]:
    """Use the model as a natural-language understanding layer.

    It does not execute anything. It only converts messy natural language into a safe,
    structured intent object that the Python code can validate and execute.
    """

    instructions = """
You are the semantic understanding layer for a simple terminal-based coding agent.
Your job is to understand the user's coding request the way a helpful assistant would, then convert it into one safe JSON object.
Do not behave like a fixed command parser or keyword dictionary.
Do not rely on a predefined list of examples.
Use broad multilingual semantic understanding, contextual reasoning, and phonetic transliteration inference.

The user may write in any of these forms:
- English
- Modern Standard Arabic
- Egyptian Arabic / colloquial Arabic
- mixed Arabic and English
- technical English terms written phonetically with Arabic letters
- misspellings, casual phrasing, shortened words, or code-switching

When the user writes an English technical term using Arabic letters, infer the intended English programming term from context. For example, infer open/close/save/print/function/class/file/folder/return/import/validation/error/loop/database/connection/window/button/event or any other technical term when the surrounding sentence makes the meaning clear. This is not a fixed mapping list; it is contextual language understanding.

Return only valid JSON. No markdown. No explanations outside JSON.

Schema:
{
  "action": "create" | "explain" | "modify" | "unclear",
  "target_file": "relative file path or null",
  "programming_language": "programming language or null",
  "task": "precise English description of the requested work",
  "user_language": "english" | "arabic" | "egyptian_arabic" | "mixed" | "unknown",
  "confidence": 0.0,
  "reason": "short reason for the selected action"
}

Interpretation rules:
1. Decide intent semantically: creating new code, explaining existing code, modifying existing code, or unclear.
2. Preserve any explicit relative filename exactly as target_file, such as main.py, app.py, index.html, src/utils.js, calculator.cpp.
3. target_file must be relative only. Never return absolute paths.
4. If the user wants a new file but did not specify a filename, keep target_file null. The create step will choose a suitable safe filename.
5. If the user asks to modify or explain but does not specify a file, use action "unclear" with confidence below 0.55.
6. If the user asks for something outside the workspace, destructive system commands, secrets, credentials, malware, or unsafe file access, use action "unclear".
7. Do not invent a target_file for modify/explain unless a filename is clearly present.
8. Keep the task field in clear English so later code-generation steps can use it reliably.
9. Use high confidence only when both intent and required file information are clear. Use low confidence when the request is vague.
""".strip()

    result = call_model(client, instructions, request, json_mode=True)
    data = parse_json_object(result)

    action = str(data.get("action", "unclear")).lower().strip()
    if action not in {"create", "explain", "modify", "unclear"}:
        action = "unclear"
    data["action"] = action

    data["target_file"] = normalize_null(data.get("target_file"))
    data["programming_language"] = normalize_null(data.get("programming_language"))
    data["confidence"] = clamp_confidence(data.get("confidence", 0.0))

    if not isinstance(data.get("task"), str) or not data["task"].strip():
        data["task"] = request.strip()

    return data


def sanitize_model_filename(filename: str) -> str:
    filename = filename.strip().strip('"').replace("\\", "/")
    filename = filename.lstrip("/")
    filename = re.sub(r"[^A-Za-z0-9_./ -]", "_", filename)
    filename = re.sub(r"\s+", "_", filename)
    filename = filename.replace("..", "_")
    filename = filename.strip("._/")
    return filename or "generated_code.py"


def create_file(client: OpenAI, workspace: Path, request: str, understanding: dict[str, Any]) -> None:
    instructions = """
You generate one complete code file for a simple terminal coding agent.
The user may write naturally in English, Arabic, Egyptian Arabic, mixed Arabic/English, or English technical words written in Arabic letters.
Use the provided structured understanding as the main source of truth.
Return only valid JSON. No markdown.

Schema:
{
  "filename": "suitable_relative_file_name_with_extension",
  "code": "complete code content"
}

Rules:
- Choose a suitable safe ASCII filename and extension based on the task and programming language.
- If the user wrote Arabic or Egyptian Arabic, understand the meaning but still use an English ASCII filename.
- Return one file only.
- The filename must be relative, safe, and must not contain an absolute path.
- The code must be complete enough to run or inspect.
- Do not include markdown fences inside the code field.
""".strip()

    model_input = json.dumps(
        {
            "original_user_request": request,
            "understanding": understanding,
        },
        ensure_ascii=False,
    )

    result = call_model(client, instructions, model_input, json_mode=True)
    data = parse_json_object(result)

    filename = sanitize_model_filename(str(data.get("filename", "generated_code.py")))
    code = data.get("code")

    if not isinstance(code, str) or not code.strip():
        raise AgentError("The model did not return valid code content.")

    target_path = resolve_inside_workspace(workspace, filename)
    target_path = unique_path(target_path)
    write_text_file(target_path, code.rstrip() + "\n")

    print(f"Created file: {target_path.relative_to(workspace)}")


def explain_file(client: OpenAI, workspace: Path, request: str, understanding: dict[str, Any]) -> None:
    target_file = understanding.get("target_file")
    if not target_file:
        raise AgentError("The request does not specify which file to explain.")

    path = resolve_inside_workspace(workspace, str(target_file))
    code = read_text_file(path)

    instructions = """
You explain code clearly for a live evaluation meeting.
If the user's original request is Arabic, Egyptian Arabic, or mixed Arabic/English, explain in clear Arabic.
Otherwise explain in English.

Explain:
1. What the file does.
2. Main functions/classes/logic.
3. Important inputs/outputs.
4. Any obvious issue or limitation.

Do not modify the code.
Keep the explanation practical and easy to defend in a meeting.
""".strip()

    model_input = json.dumps(
        {
            "file_name": str(path.relative_to(workspace)),
            "original_user_request": request,
            "understanding": understanding,
            "code": code,
        },
        ensure_ascii=False,
    )

    explanation = call_model(client, instructions, model_input)
    print("\nExplanation:\n")
    print(explanation.strip())


def modify_file(client: OpenAI, workspace: Path, request: str, understanding: dict[str, Any]) -> None:
    target_file = understanding.get("target_file")
    if not target_file:
        raise AgentError("The request does not specify which file to modify.")

    path = resolve_inside_workspace(workspace, str(target_file))
    original_code = read_text_file(path)

    backup_path = create_backup(path)

    instructions = """
You modify one existing code file according to the user's request.
The user may write naturally in English, Arabic, Egyptian Arabic, mixed Arabic/English, or English technical words written in Arabic letters.
Use the structured understanding as the main source of truth.
Return only valid JSON. No markdown.

Schema:
{
  "code": "complete modified file content",
  "summary": "short explanation of the changes"
}

Rules:
- Return the full modified file, not a patch.
- Preserve unrelated code as much as possible.
- If the user's request is Arabic, Egyptian Arabic, or mixed Arabic/English, write the summary in Arabic.
- Do not include markdown fences inside the code field.
""".strip()

    model_input = json.dumps(
        {
            "file_name": str(path.relative_to(workspace)),
            "original_user_request": request,
            "understanding": understanding,
            "original_code": original_code,
        },
        ensure_ascii=False,
    )

    result = call_model(client, instructions, model_input, json_mode=True)
    data = parse_json_object(result)

    modified_code = data.get("code")
    summary = data.get("summary", "File modified.")

    if not isinstance(modified_code, str) or not modified_code.strip():
        raise AgentError("The model did not return valid modified code.")

    write_text_file(path, modified_code.rstrip() + "\n")

    print(f"Backup created: {backup_path.relative_to(workspace)}")
    print(f"Modified file: {path.relative_to(workspace)}")
    print(f"Change summary: {summary}")


def handle_request(client: OpenAI, workspace: Path, request: str) -> None:
    understanding = understand_request(client, request)
    action = understanding["action"]
    confidence = understanding.get("confidence", 0.0)

    if action == "unclear" or confidence < LOW_CONFIDENCE_THRESHOLD:
        reason = understanding.get("reason", "The request is unclear.")
        raise AgentError(
            "Request is unclear. "
            f"Reason: {reason} "
            "Rewrite the request with the target file and the required change or output."
        )

    if action == "create":
        create_file(client, workspace, request, understanding)
    elif action == "explain":
        explain_file(client, workspace, request, understanding)
    elif action == "modify":
        modify_file(client, workspace, request, understanding)
    else:
        raise AgentError("Request is unclear.")


def main() -> None:
    configure_terminal_encoding()
    load_environment()
    print_header()

    try:
        client = get_client()
        workspace = ask_for_workspace()
        print(f"Workspace selected: {workspace}\n")
    except AgentError as exc:
        print(f"Error: {exc}")
        sys.exit(1)

    while True:
        try:
            request = input("agent> ").strip()
            if request.lower() in {"exit", "quit", "خروج", "اقفل", "انهاء", "إنهاء"}:
                print("Goodbye.")
                break
            if not request:
                print("Error: Request cannot be empty.")
                continue

            handle_request(client, workspace, request)

        except KeyboardInterrupt:
            print("\nGoodbye.")
            break
        except AgentError as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    main()
