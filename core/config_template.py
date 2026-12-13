import os
import re

MICROPHONE_NAME = ""  # Пусто = авто-выбор микрофона по умолчанию при первом запуске

# PIPER
PIPER_VOICE = "ruslan"
PIPER_LENGTH_SCALE = 0.83      # скорость (меньше = быстрее)
PIPER_NOISE_SCALE = 0.50       # эмоциональность
PIPER_NOISE_W = 0.70           # четкость

# WEATHER
WEATHER_CITY = "Саратов"

# TELEGRAM BOT
TELEGRAM_ENABLED = False # включить/выключить Telegram-бота
TELEGRAM_BOT_TOKEN = 'TEST:123' # токен от @BotFather
TELEGRAM_ALLOWED_IDS = ''       # ID пользователей через запятую (пусто = доступ всем)
TELEGRAM_CONTROL_KEY = ''       # спец. ключ для управления Jarvis через бота (например: "jarvis:on")
TELEGRAM_PROXY = ''             # прокси для api.telegram.org, если нужен (например: "http://127.0.0.1:7890")

# PLUGINS
PLUGIN_MATCH_THRESHOLD = 65    # 0..100 — ниже = более нечёткое совпадение (фразы не нужно говорить буква в букву)
ENABLE_PLUGINS = True

# LLM
LLM_DEVICE = "cpu"             # "cpu" — процессор, "gpu" — видеокарта
LLM_GPU_LAYERS = -1            # сколько слоёв на видеокарту (-1 = все; если мало VRAM — 20..30)
LLM_THREADS = 0                # потоки CPU (0 = авто)
LLM_CTX = 4096                 # размер контекста
LLM_PRELOAD = False            # грузить модель при старте (True) или при первом вопросе (False)
MEMORY_SORT_EVERY = 20         # анализ памяти раз в N сообщений

# LLM ПРОВАЙДЕР
# "local" — локальная модель через llama.cpp (по умолчанию)
# "cloud" — облачная модель (FreeLLM и аналоги через OpenAI-совместимый API)
LLM_PROVIDER = 'cloud'

# Настройки облачного провайдера (FreeLLM / OpenRouter / любой OpenAI-совместимый API)
LLM_CLOUD_BASE_URL = "https://openrouter.ai/api/v1"      # базовый URL API
LLM_CLOUD_API_KEY = ""  # API ключ (получить на freellm.ai)
LLM_CLOUD_MODEL = "gpt-4o-mini"                        # название модели у провайдера
LLM_CLOUD_TIMEOUT = 30                                 # таймаут запроса в секундах

# ===== WAKE WORD ENGINE SELECTION =====
# porcupine — рекомендуемый (точный, быстрый, промышленный стандарт, ключ вставлять ниже)
# vosk — использует уже загруженную модель Vosk (не требует ключа)
# rustpotter — текущий движок на 6 моделях
# precise — Mycroft Precise (нужен пакет precise-runner и модель models/precise/jarvis.tflite)
WAKE_ENGINE = "vosk" # "porcupine" | "vosk" | "rustpotter" | "precise"

#====================================================================================================================================================================================








# Porcupine (Picovoice) — https://console.picovoice.ai/
PORCUPINE_ACCESS_KEY = ""        # Вставьте ваш AccessKey здесь
PORCUPINE_SENSITIVITY = 0.6      # 0.0-1.0, выше = чувствительнее
PORCUPINE_KEYWORDS = ("jarvis",) # Ключевые слова (built-in: "jarvis", "alexa", "hey google", и др.)

# Vosk wake-word
VOSK_WAKE_KEYWORDS = ("джарвис",)
VOSK_WAKE_THRESHOLD = 0.5

# Precise (Mycroft) — порог срабатывания
PRECISE_TRIGGER_LEVEL = 0.5  # 0.0-1.0, выше = чувствительнее

WAKE_THRESHOLD = 0.6  # ниже - чувствительнее (и больше ложных)
WAKE_MIN_SCORES = 5
WAKE_EAGER = True
WAKE_EXTRA_ARGS = []  # например ["--gain-normalizer", "--band-pass"]
# точные имена флагов: rustpotter-cli spot --help
WAKE_MODELS = None  # список имён .rpw; None = список по умолчанию
WAKE_KILL_STALE = True
WAKE_EXE = r"models\rustpotter\rustpotter-cli.exe"

# Доп. настройки фильтрации (подбираются автоматически, можно переопределить):
WAKE_MIN_GAIN = 0.3          # --min-gain  для gain-normalizer
WAKE_MAX_GAIN = 2.5          # --max-gain
WAKE_LOW_CUTOFF = 80         # --low-cutoff (band-pass нижний)
WAKE_HIGH_CUTOFF = 4000      # --high-cutoff (band-pass верхний)


def set_config(name, value):
    """Меняет настройку в пользовательском конфиге (jarvis_config.py) и сохраняет её."""
    # Update in-memory globals
    globals()[name] = value

    # User config lives in the project root: <root>/jarvis_config.py
    user_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "jarvis_config.py")
    if not os.path.exists(user_path):
        # If somehow missing, fallback to template
        user_path = os.path.abspath(__file__)

    with open(user_path, "r", encoding="utf-8") as f:
        data = f.read()

    new_line = f"{name} = {value!r}"
    data, count = re.subn(
        rf"^{re.escape(name)}\s*=[^\n]*", lambda m: new_line + " ", data, count=1, flags=re.M
    )
    if count == 0:
        data += f"\n{new_line}\n"

    with open(user_path, "w", encoding="utf-8") as f:
        f.write(data)

    print(f"CONFIG SAVED: {name} = {value!r}")