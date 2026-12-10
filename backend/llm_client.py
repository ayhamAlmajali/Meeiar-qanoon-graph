import hashlib
import json
import math
import os
from pathlib import Path
import re
import time
from typing import Any
import urllib.error
import urllib.request

_ENV_LOADED = False
_EMBEDDER = None
_EMBEDDER_FAILED = False
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def _load_env_if_needed(force: bool = False) -> None:
    global _ENV_LOADED
    if _ENV_LOADED and not force:
        return

    backend_dir = Path(__file__).resolve().parent
    project_root = backend_dir.parent
    for env_path in (project_root / ".env", backend_dir / ".env"):
        if not env_path.exists():
            continue
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and (force or k not in os.environ or not os.environ[k].strip()):
                os.environ[k] = v

    _ENV_LOADED = True


_load_env_if_needed(force=True)


def _clean_response_text(text: str) -> str:
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    cleaned = re.sub(r"<think>.*$", "", cleaned, flags=re.DOTALL).strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        cleaned = "\n".join(line for line in lines if not line.strip().startswith("```")).strip()
    return cleaned


def _post_json_with_retry(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    timeout: int,
    max_retries: int = 2,
) -> dict[str, Any]:
    encoded_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    last_exc: Exception | None = None

    for attempt in range(max_retries + 1):
        req = urllib.request.Request(
            url,
            data=encoded_body,
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as http_err:
            last_exc = http_err
            if http_err.code in {400, 401, 403, 404}:
                raise
            if attempt < max_retries:
                time.sleep(0.8 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as net_err:
            last_exc = net_err
            if attempt < max_retries:
                time.sleep(0.8 * (attempt + 1))
                continue
            raise

    raise RuntimeError(f"فشل الاتصال بالخدمة: {last_exc}")


def _call_groq(prompt: str, json_mode: bool = True, temperature: float = 0.1) -> str:
    _load_env_if_needed(force=True)
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY غير مضبوط في متغيرات البيئة")

    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile"
    timeout_sec = int(os.getenv("GROQ_TIMEOUT_SECONDS", "25"))
    payload: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    data = _post_json_with_retry(
        url="https://api.groq.com/openai/v1/chat/completions",
        payload=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "Mozilla/5.0",
        },
        timeout=timeout_sec,
        max_retries=2,
    )
    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
    return _clean_response_text(content)


def generate_text(prompt: str, json_mode: bool = True, temperature: float = 0.1) -> str:
    _load_env_if_needed(force=True)
    provider = os.getenv("LLM_PROVIDER", "groq").strip().lower()
    if provider == "none":
        raise RuntimeError("LLM_PROVIDER مضبوط على none")
    return _call_groq(prompt, json_mode=json_mode, temperature=temperature)


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = _clean_response_text(raw_text)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = cleaned[start : end + 1]
        parsed = json.loads(candidate)
        if isinstance(parsed, dict):
            return parsed

    raise ValueError("استجابة النموذج لا تحتوي على كائن JSON صالح.")


def generate_json(prompt: str, temperature: float = 0.1) -> dict[str, Any]:
    raw = generate_text(prompt, json_mode=True, temperature=temperature)
    return _extract_json_object(raw)


def _get_local_embedder():
    global _EMBEDDER, _EMBEDDER_FAILED
    if _EMBEDDER is not None:
        return _EMBEDDER
    if _EMBEDDER_FAILED:
        return None
    model_name = os.getenv("EMBEDDING_MODEL", "").strip()
    is_render = os.getenv("RENDER", "").strip().lower() in {"1", "true", "yes"}
    if model_name.lower() in {"none", "off", "disabled"} or (not model_name and is_render):
        _EMBEDDER_FAILED = True
        return None
    try:
        from sentence_transformers import SentenceTransformer
        target_model = model_name or DEFAULT_EMBEDDING_MODEL
        _EMBEDDER = SentenceTransformer(target_model)
        return _EMBEDDER
    except Exception:
        _EMBEDDER_FAILED = True
        return None


def _hash_fallback_embedding(text: str, dim: int = 384) -> list[float]:
    vec = [0.0] * dim
    tokens = re.findall(r"[\w؀-ۿ]+", (text or "").lower())
    if not tokens:
        return vec
    for tok in tokens:
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        idx = h % dim
        sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def compute_embedding(text: str) -> list[float]:
    clean = (text or "").strip()
    if not clean:
        return []
    embedder = _get_local_embedder()
    if embedder is not None:
        vec = embedder.encode(clean, normalize_embeddings=True)
        return [float(x) for x in vec.tolist()]
    return _hash_fallback_embedding(clean)
