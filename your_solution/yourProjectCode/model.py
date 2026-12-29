"""Local model adapter. No network/API key is required after downloading the model."""
import json
import os
from urllib.request import Request, urlopen

MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:1.7b")
BACKEND = os.environ.get("MODEL_BACKEND", "ollama")
URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11435" if BACKEND == "llama_cpp" else "http://127.0.0.1:11434").rstrip("/")

def ask(prompt, payload, *, tokens=512, context=8192):
    request = {
        "model": MODEL,
        "messages": [{"role": "system", "content": prompt},
                     {"role": "user", "content": json.dumps(payload, ensure_ascii=False, separators=(",", ":"))}],
        "stream": False, "format": "json", "think": False,
        "options": {"temperature": 0, "seed": 42, "num_ctx": context, "num_predict": tokens},
    }
    endpoint = "/api/chat"
    if BACKEND == "llama_cpp":
        endpoint = "/v1/chat/completions"
        request = {"model": MODEL, "messages": request["messages"], "stream": False,
                   "response_format": {"type": "json_object"}, "chat_template_kwargs": {"enable_thinking": False},
                   "temperature": 0, "seed": 42, "max_tokens": tokens}
    # Never fabricate a model response if the local server is unavailable.
    with urlopen(Request(URL + endpoint, data=json.dumps(request).encode(),
                         headers={"Content-Type": "application/json"}), timeout=240) as response:
        result = json.load(response)
    return result["choices"][0]["message"]["content"] if BACKEND == "llama_cpp" else result["message"]["content"]

def propose(prompt, payload, *, enabled=True):
    if not enabled:
        return {"source": "deterministic", "response": None}
    try:
        raw = ask(prompt, payload)
        return {"source": MODEL, "backend": BACKEND, "raw": raw, "response": json.loads(raw)}
    except Exception as exc:
        return {"source": "deterministic_fallback", "error": str(exc), "response": None}
