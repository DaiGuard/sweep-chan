#!/usr/bin/env python3
"""Ollama MCP (Model Context Protocol) Server for RoboSweep AI Subagents.

Provides JSON-RPC 2.0 stdio MCP server for interacting with local Docker Ollama
container (http://localhost:11434). Uses only Python standard library.
"""

import json
import os
import sys
import urllib.error
import urllib.request

OLLAMA_ENDPOINT = os.environ.get("OLLAMA_ENDPOINT", "http://localhost:11434")

TOOLS_DEFINITIONS = [
    {
        "name": "ollama_generate",
        "description": (
            "Generate text or code using local Ollama model (default:"
            " qwen2.5-coder:7b). Useful for C++/Python packet definitions, unit"
            " tests, or general code generation without consuming cloud tokens."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "The prompt or instruction for generation.",
                },
                "model": {
                    "type": "string",
                    "description": (
                        "Ollama model name. Defaults to 'qwen2.5-coder:7b'."
                    ),
                    "default": "qwen2.5-coder:7b",
                },
                "system": {
                    "type": "string",
                    "description": "Optional system prompt or persona.",
                    "default": "",
                },
                "temperature": {
                    "type": "number",
                    "description": "Sampling temperature (0.0 to 1.0).",
                    "default": 0.2,
                },
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "ollama_summarize_file",
        "description": (
            "Directly read a local file (datasheet, BOM, log, or code) on disk,"
            " process it through local Ollama model (default: qwen2.5:7b), and"
            " return the extracted specifications or summary. Completely avoids"
            " flooding cloud LLM context with large file contents."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Absolute or workspace-relative path to the file.",
                },
                "instruction": {
                    "type": "string",
                    "description": (
                        "Specific extraction or summarization instruction"
                        " (e.g., target ratings, pinouts, schema)."
                    ),
                    "default": (
                        "Extract key electrical ratings, pinouts, and"
                        " recommended passive component values in structured"
                        " Markdown."
                    ),
                },
                "model": {
                    "type": "string",
                    "description": "Ollama model name. Defaults to 'qwen2.5:7b'.",
                    "default": "qwen2.5:7b",
                },
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "ollama_list_models",
        "description": (
            "List all locally downloaded models in the Docker Ollama container."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
]


def ollama_api_request(path: str, data: dict = None, method: str = "GET") -> dict:
  """Send HTTP request to Ollama server."""
  url = f"{OLLAMA_ENDPOINT}{path}"
  body = json.dumps(data).encode("utf-8") if data else None
  headers = {"Content-Type": "application/json"} if body else {}

  req = urllib.request.Request(url, data=body, headers=headers, method=method)
  try:
    with urllib.request.urlopen(req, timeout=300) as response:
      return json.loads(response.read().decode("utf-8"))
  except urllib.error.URLError as e:
    raise RuntimeError(
        f"Failed to communicate with Ollama at {OLLAMA_ENDPOINT}: {e}"
    ) from e


def handle_ollama_generate(arguments: dict) -> str:
  prompt = arguments.get("prompt", "")
  model = arguments.get("model", "qwen2.5-coder:7b")
  system = arguments.get("system", "")
  temperature = arguments.get("temperature", 0.2)

  payload = {
      "model": model,
      "prompt": prompt,
      "stream": False,
      "options": {"temperature": temperature},
  }
  if system:
    payload["system"] = system

  res = ollama_api_request("/api/generate", payload, method="POST")
  return res.get("response", "")


def handle_ollama_summarize_file(arguments: dict) -> str:
  file_path = arguments.get("file_path", "")
  instruction = arguments.get(
      "instruction",
      "Extract key specifications and summarize in structured Markdown.",
  )
  model = arguments.get("model", "qwen2.5:7b")

  if not os.path.exists(file_path):
    raise FileNotFoundError(f"Target file does not exist: {file_path}")

  with open(file_path, "r", encoding="utf-8", errors="replace") as f:
    content = f.read()

  full_prompt = (
      f"Instruction: {instruction}\n\n"
      f"--- DOCUMENT CONTENT ({os.path.basename(file_path)}) ---\n"
      f"{content}\n"
  )

  payload = {
      "model": model,
      "prompt": full_prompt,
      "system": (
          "You are an expert embedded systems and electronic hardware"
          " documentation engineer."
      ),
      "stream": False,
      "options": {"temperature": 0.1},
  }

  res = ollama_api_request("/api/generate", payload, method="POST")
  return res.get("response", "")


def handle_ollama_list_models() -> str:
  res = ollama_api_request("/api/tags", method="GET")
  models = [m.get("name") for m in res.get("models", [])]
  return f"Locally available Ollama models ({len(models)}):\n" + "\n".join(
      f"- {m}" for m in models
  )


def send_response(response: dict):
  """Send a JSON-RPC response to stdout followed by a newline."""
  serialized = json.dumps(response, ensure_ascii=False)
  sys.stdout.write(serialized + "\n")
  sys.stdout.flush()


def run_stdio_server():
  """Main JSON-RPC stdio event loop."""
  sys.stderr.write(f"[ollama-mcp] Starting server connected to {OLLAMA_ENDPOINT}...\n")
  sys.stderr.flush()

  while True:
    line = sys.stdin.readline()
    if not line:
      break
    line = line.strip()
    if not line:
      continue

    try:
      request = json.loads(line)
    except Exception as e:
      sys.stderr.write(f"[ollama-mcp] JSON parse error: {e}\n")
      continue

    req_id = request.get("id")
    method = request.get("method")
    params = request.get("params", {})

    # Handle notifications (no response needed)
    if method == "notifications/initialized":
      continue

    # Handle methods
    if method == "initialize":
      send_response({
          "jsonrpc": "2.0",
          "id": req_id,
          "result": {
              "protocolVersion": "2024-11-05",
              "capabilities": {"tools": {}},
              "serverInfo": {"name": "ollama-mcp", "version": "1.0.0"},
          },
      })
    elif method == "tools/list":
      send_response({
          "jsonrpc": "2.0",
          "id": req_id,
          "result": {"tools": TOOLS_DEFINITIONS},
      })
    elif method == "tools/call":
      tool_name = params.get("name")
      arguments = params.get("arguments", {})
      try:
        if tool_name == "ollama_generate":
          result_text = handle_ollama_generate(arguments)
        elif tool_name == "ollama_summarize_file":
          result_text = handle_ollama_summarize_file(arguments)
        elif tool_name == "ollama_list_models":
          result_text = handle_ollama_list_models()
        else:
          send_response({
              "jsonrpc": "2.0",
              "id": req_id,
              "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"},
          })
          continue

        send_response({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": result_text}],
                "isError": False,
            },
        })
      except Exception as e:
        sys.stderr.write(f"[ollama-mcp] Tool error in {tool_name}: {e}\n")
        send_response({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": f"Error: {str(e)}"}],
                "isError": True,
            },
        })
    else:
      send_response({
          "jsonrpc": "2.0",
          "id": req_id,
          "error": {"code": -32601, "message": f"Method not found: {method}"},
      })


def main():
  # Standalone CLI test mode
  if len(sys.argv) > 1:
    arg = sys.argv[1]
    if arg == "--test-ping":
      try:
        models_text = handle_ollama_list_models()
        print("[TEST OK] Connected to Ollama successfully:")
        print(models_text)
        sys.exit(0)
      except Exception as e:
        print(f"[TEST FAIL] {e}", file=sys.stderr)
        sys.exit(1)
    elif arg == "--test-summarize" and len(sys.argv) > 2:
      try:
        summary = handle_ollama_summarize_file({"file_path": sys.argv[2]})
        print("[TEST OK] Summary output:")
        print(summary)
        sys.exit(0)
      except Exception as e:
        print(f"[TEST FAIL] {e}", file=sys.stderr)
        sys.exit(1)

  # Default: run stdio server
  run_stdio_server()


if __name__ == "__main__":
  main()
