import gc
import json
import os
import threading

import requests

import llama_cpp
from llama_cpp import Llama

from core import config

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "models", "qwen", "Qwen2.5-3B-Instruct-Q4_K_M.gguf")

JARVIS_PROMPT = """Ты JARVIS — персональный голосовой AI-ассистент.
- отвечай только на русском языке, кратко (1–3 предложения)
- называй пользователя «сэр»
- не выдумывай факты; если ответа нет в памяти — скажи, что не знаешь
- не повторяй вопрос и не говори, что ты языковая модель
- без markdown, списков и эмодзи: ответ будет озвучен"""

_llm = None
_loaded_device = None
_lock = threading.Lock()

# Cloud provider singleton
_cloud_client = None


# -------------------------
# ЛОКАЛЬНЫЙ ПРОВАЙДЕР (llama.cpp)
# -------------------------

def gpu_available():
    """True, если llama-cpp-python собран с поддержкой видеокарты (CUDA/Vulkan)."""
    try:
        return bool(llama_cpp.llama_supports_gpu_offload())
    except Exception:
        return False


def _wanted_device():
    dev = str(getattr(config, "LLM_DEVICE", "cpu")).lower()
    if dev in ("gpu", "cuda"):
        if gpu_available():
            return "gpu"
        print("⚠️ llama-cpp-python без поддержки GPU — работаю на CPU")
    return "cpu"


def _get_llm():
    global _llm, _loaded_device
    if _llm is None:
        device = _wanted_device()
        gpu_layers = int(getattr(config, "LLM_GPU_LAYERS", -1)) if device == "gpu" else 0
        threads = int(getattr(config, "LLM_THREADS", 0)) or max(2, (os.cpu_count() or 4) // 2)

        print(f"🧠 Loading LLM on {device.upper()} (gpu_layers={gpu_layers}, threads={threads})...")
        _llm = Llama(
            model_path=MODEL_PATH,
            n_ctx=int(getattr(config, "LLM_CTX", 4096)),
            n_threads=threads,
            n_gpu_layers=gpu_layers,
            verbose=False,
        )
        _loaded_device = device
        print(f"🧠 LLM READY ({device.upper()})")
    return _llm


def current_device():
    """'cpu' / 'gpu' / None (модель ещё не загружена)."""
    return _loaded_device


def unload():
    global _llm, _loaded_device
    with _lock:
        if _llm is not None:
            try:
                _llm.close()
            except Exception:
                pass
            _llm = None
            _loaded_device = None
            gc.collect()
            print("🧠 LLM UNLOADED")


def set_device(device):
    """Переключить устройство. Модель перезагрузится при следующем запросе."""
    device = "gpu" if str(device).lower() in ("gpu", "cuda") else "cpu"
    config.set_config("LLM_DEVICE", device)
    unload()
    return device


def preload():
    try:
        with _lock:
            _get_llm()
    except Exception as e:
        print("LLM LOAD ERROR:", e)


# -------------------------
# ОБЛАЧНЫЙ ПРОВАЙДЕР (FreeLLM / OpenAI-совместимый API)
# -------------------------

def _get_cloud_client():
    """Возвращает настроенный клиент для облачного API (просто словарь с параметрами)."""
    global _cloud_client
    if _cloud_client is None:
        _cloud_client = {
            "base_url": getattr(config, "LLM_CLOUD_BASE_URL", "https://api.freellm.ai/v1"),
            "api_key": getattr(config, "LLM_CLOUD_API_KEY", ""),
            "model": getattr(config, "LLM_CLOUD_MODEL", "gpt-4o-mini"),
            "timeout": int(getattr(config, "LLM_CLOUD_TIMEOUT", 30)),
        }
    return _cloud_client


def cloud_generate(messages, temperature=0.7, max_tokens=600):
    """Запрос к облачному LLM через OpenAI-совместимый API.

    max_tokens побольше по умолчанию: reasoning-модели (gpt-oss) тратят
    токены на «размышления», при малом бюджете content остаётся пустым.
    """
    client = _get_cloud_client()
    api_key = client["api_key"]
    if not api_key:
        print("CLOUD LLM ERROR: API key not set (LLM_CLOUD_API_KEY)")
        return ""

    url = client["base_url"].rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": client["model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    try:
        resp = requests.post(
            url,
            headers=headers,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            timeout=client["timeout"],
        )
        resp.raise_for_status()
        data = resp.json()
        message = data["choices"][0]["message"]
        content = (message.get("content") or "").strip()
        if not content:
            # reasoning-модели (gpt-oss и т.п.) могут вернуть ответ в поле reasoning:
            # берём последнюю строку без кавычек-обёрток, отбрасывая размышления
            reasoning = (message.get("reasoning") or "").strip()
            if reasoning:
                content = reasoning.replace("\n", " ")[-200:].strip()
        return content
    except Exception as e:
        print("CLOUD LLM ERROR:", e)
        return ""


def set_cloud_config(base_url=None, api_key=None, model=None, timeout=None):
    """Обновить настройки облачного провайдера и сбросить кэш клиента."""
    global _cloud_client
    if base_url is not None:
        config.set_config("LLM_CLOUD_BASE_URL", base_url)
    if api_key is not None:
        config.set_config("LLM_CLOUD_API_KEY", api_key)
    if model is not None:
        config.set_config("LLM_CLOUD_MODEL", model)
    if timeout is not None:
        config.set_config("LLM_CLOUD_TIMEOUT", timeout)
    _cloud_client = None
    print("☁️ CLOUD LLM CONFIG UPDATED")


# -------------------------
# ОБЩИЙ ИНТЕРФЕЙС
# -------------------------

def generate(messages, temperature=0.7, max_tokens=600):
    """Генерация ответа через выбранный провайдер (local / cloud)."""
    provider = str(getattr(config, "LLM_PROVIDER", "local")).lower()

    if provider == "cloud":
        return cloud_generate(messages, temperature=temperature, max_tokens=max_tokens)

    # local (llama.cpp)
    with _lock:
        resp = _get_llm().create_chat_completion(
            messages=messages, temperature=temperature, max_tokens=max_tokens
        )
    return resp["choices"][0]["message"]["content"].strip()


def complete(prompt, system=JARVIS_PROMPT, temperature=0.3, max_tokens=600):
    try:
        return generate(
            [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except Exception as e:
        print("LLAMA ERROR:", e)
        return ""


def complete_local(prompt, system=JARVIS_PROMPT, temperature=0.3, max_tokens=600):
    """Генерация через локальный llama.cpp независимо от LLM_PROVIDER.

    Нужен как fallback, когда облачный провайдер недоступен (например,
    Groq отвечает 403 из-за сетевого блока).
    """
    try:
        with _lock:
            resp = _get_llm().create_chat_completion(
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
        return resp["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print("LOCAL LLM ERROR:", e)
        return ""


def ask_ai(text, memory_context="", history=None):
    system = JARVIS_PROMPT
    if memory_context:
        system += f"\n\nПАМЯТЬ О ПОЛЬЗОВАТЕЛЕ:\n{memory_context}"

    messages = [{"role": "system", "content": system}]
    for role, msg in history or []:
        messages.append({"role": "user" if role == "user" else "assistant", "content": msg})
    messages.append({"role": "user", "content": text})

    try:
        return generate(messages)
    except Exception as e:
        print("LLM ERROR:", e)
        if str(getattr(config, "LLM_PROVIDER", "local")).lower() == "cloud":
            return "Облачный ИИ недоступен, сэр."
        return "Локальный ИИ недоступен, сэр."


def set_provider(provider):
    """Переключить провайдера LLM: 'local' или 'cloud'."""
    provider = str(provider).lower()
    if provider not in ("local", "cloud"):
        raise ValueError(f"Unknown provider: {provider}")
    config.set_config("LLM_PROVIDER", provider)
    unload()
    return provider


def current_provider():
    return str(getattr(config, "LLM_PROVIDER", "local")).lower()
