# Model and Agent Explanation

## Model/API Used

This project uses the OpenAI cloud API through the official Python SDK.

Default model:

```text
gpt-4o-mini
```

The model can be changed from the `.env` file:

```env
OPENAI_MODEL=gpt-4o-mini
```

The API key is not written inside the code. It is loaded from an environment variable:

```env
OPENAI_API_KEY=your_real_openai_api_key_here
```

## Why a Cloud API Was Used

The task requires a model/API connected to the project with an API key. A cloud API is useful for live testing because:

- It does not consume local GPU resources.
- It is usually faster than running a local model on a weak machine.
- It gives stronger natural-language understanding.
- It handles English, Arabic, Egyptian Arabic, mixed Arabic/English, and phonetic technical phrasing.

## How the Agent Works

The agent has five main stages:

```text
Start terminal program
↓
Ask for workspace folder
↓
Read user request
↓
Use the cloud model to understand the request semantically
↓
Perform create / explain / modify safely inside workspace
```

## Semantic Understanding Layer

This version does not rely on a fixed dictionary of examples. The Python code does not contain a keyword table that maps every Arabic or Egyptian word to an action.

Instead, the raw user request is sent to the model with instructions to infer meaning from context. The model can understand:

- Natural English.
- Modern Standard Arabic.
- Egyptian Arabic.
- Mixed Arabic/English.
- Technical English terms written phonetically in Arabic letters.
- Casual wording and imperfect spelling.

The model returns a structured JSON object:

```json
{
  "action": "create | explain | modify | unclear",
  "target_file": "relative file path or null",
  "programming_language": "programming language or null",
  "task": "precise English description",
  "user_language": "english | arabic | egyptian_arabic | mixed | unknown",
  "confidence": 0.0,
  "reason": "short reason"
}
```

The examples in the README are only demonstration inputs. They are not used as stored commands or fixed parser data.

## Why JSON Is Used

The model understands language. The Python code executes safely.

JSON separates these two responsibilities:

```text
Natural user request
↓
Model converts meaning to structured JSON
↓
Python validates action, path, confidence, and workspace safety
↓
Python performs the file operation
```

This makes the agent feel closer to a conversational assistant while keeping the actual implementation simple enough for Task #1.

## Create File Flow

When the action is `create`:

1. The model chooses a safe filename and extension.
2. The model generates complete code.
3. The Python program sanitizes the filename.
4. The file is written inside the workspace only.
5. If a file with the same name already exists, a unique name is used.

## Explain File Flow

When the action is `explain`:

1. The agent checks that the file name is provided.
2. The path is resolved inside the workspace.
3. The file is read as UTF-8 text.
4. The code is sent to the model.
5. The explanation is printed in the terminal.

If the request is Arabic or Egyptian Arabic, the explanation is returned in Arabic.

## Modify File Flow

When the action is `modify`:

1. The agent checks that the file name is provided.
2. The path is resolved inside the workspace.
3. The original file is read.
4. A backup copy is created first.
5. The original code and user request are sent to the model.
6. The model returns the complete modified file.
7. The agent overwrites the original file with the modified version.
8. A short change summary is printed.

Backup example:

```text
app.py.backup_20260630_213015
```

## Workspace Protection

The workspace protection is handled by Python, not by the model.

The agent rejects:

- Empty paths
- Absolute paths
- Paths using `../` to escape the workspace
- Non-existing files for explain/modify
- Non-text files
- Very large files

This ensures that all file operations remain inside the selected workspace folder.

## Error Handling

The agent prints clear errors for common cases:

- Missing API key
- Missing dependencies
- Missing workspace
- Non-existing file
- Invalid model JSON response
- Empty model response
- Unclear user request
- Attempt to access files outside the workspace

## Scope Limits

This is still a simple single coding agent.

It does not include:

- Memory
- RAG
- Multi-agent logic
- Autonomous planning
- Scheduling
- GUI
- Database

The goal is a clean working first version that can be explained and tested live.
