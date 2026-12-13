"""Telegram-бот: переписка с JARVIS и голосовые сообщения из мессенджера."""

#!/usr/bin/env python3
"""
Telegram-бот для управления JARVIS с телефона.
Запуск: python telegram_bot.py (или интегрирован в main.py через --telegram)

Настройка в core/config.py:
- TELEGRAM_BOT_TOKEN — получить у @BotFather
- TELEGRAM_ALLOWED_IDS — Telegram ID разрешенных пользователей (через запятую, пусто = всем)
- TELEGRAM_CONTROL_KEY — спец. ключ для управления Jarvis (например: "jarvis:on")
"""

import json
import os
import sys
import threading
import time
from datetime import datetime

import requests

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)
if BASE not in sys.path:
    sys.path.insert(0, BASE)

# -------------------------
# КОНФИГУРАЦИЯ БОТА (из core/config.py)
# -------------------------

from core import config

TELEGRAM_ENABLED = getattr(config, "TELEGRAM_ENABLED", True)
BOT_TOKEN = getattr(config, "TELEGRAM_BOT_TOKEN", "") or os.environ.get("TELEGRAM_BOT_TOKEN", "")
ALLOWED_IDS_STR = getattr(config, "TELEGRAM_ALLOWED_IDS", "") or os.environ.get("TELEGRAM_ALLOWED_IDS", "")
ALLOWED_IDS = [
    int(x.strip())
    for x in ALLOWED_IDS_STR.split(",")
    if x.strip().isdigit()
]
CONTROL_KEY = getattr(config, "TELEGRAM_CONTROL_KEY", "") or os.environ.get("TELEGRAM_CONTROL_KEY", "")

# Прокси для доступа к api.telegram.org (например: "http://127.0.0.1:7890")
TELEGRAM_PROXY = getattr(config, "TELEGRAM_PROXY", "") or os.environ.get("TELEGRAM_PROXY", "")

API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

# Единая HTTP-сессия (с прокси, если задан) для всех запросов бота
_session = requests.Session()
if TELEGRAM_PROXY:
    _session.proxies = {"http": TELEGRAM_PROXY, "https": TELEGRAM_PROXY}
    print(f"TELEGRAM BOT: используется прокси {TELEGRAM_PROXY}")

# -------------------------
# ГЛОБАЛЬНЫЙ РОУТЕР (передаётся из main.py)
# -------------------------

_router = None
_bot_thread = None
_stop_event = threading.Event()
_offset = 0


# -------------------------
# HELPERS
# -------------------------

def is_allowed(user_id, text=None):
    """Если список пуст — доступ открыт для всех (для теста). Иначе проверяем ID или спец. ключ."""
    if not ALLOWED_IDS:
        return True
    if user_id in ALLOWED_IDS:
        return True
    # Проверка спец. ключа (если задан)
    if CONTROL_KEY and text and CONTROL_KEY in text:
        return True
    return False


def send_message(chat_id, text, parse_mode=None):
    """Отправить сообщение в Telegram."""
    if not BOT_TOKEN:
        print("TELEGRAM BOT: токен не настроен")
        return False

    payload = {"chat_id": chat_id, "text": text}
    if parse_mode:
        payload["parse_mode"] = parse_mode

    try:
        resp = _session.post(
            f"{API_URL}/sendMessage",
            json=payload,
            timeout=15,
        )
        resp.raise_for_status()
        return True
    except Exception as e:
        print("TELEGRAM SEND ERROR:", e)
        return False


def answer_callback_query(callback_query_id, text=""):
    try:
        _session.post(
            f"{API_URL}/answerCallbackQuery",
            json={"callback_query_id": callback_query_id, "text": text},
            timeout=10,
        )
    except Exception:
        pass


# -------------------------
# КОМАНДЫ
# -------------------------

def handle_start(chat_id):
    text = (
        "🤖 <b>JARVIS — голосовой ассистент</b>\n\n"
        "Я могу принимать команды и пересылать их вашему ПК.\n\n"
        "<b>Доступные команды:</b>\n"
        "/start — это сообщение\n"
        "/help — справка\n"
        "/status — состояние системы\n"
        "/ai on — включить режим ИИ (общение)\n"
        "/ai off — выключить режим ИИ (только команды)\n"
        "/update — проверить обновления\n"
        "/restart — перезапустить JARVIS\n"
        "/plugins — список плагинов\n"
        "<i>Любой другой текст</i> — будет обработан как запрос к JARVIS\n\n"
        f"<b>Доступ:</b> по ID или спец. ключу в сообщении ({CONTROL_KEY if CONTROL_KEY else 'не задан'})"
    )
    send_message(chat_id, text, parse_mode="HTML")


def handle_help(chat_id):
    handle_start(chat_id)


def handle_status(chat_id):
    if not _router:
        send_message(chat_id, "⚠️ JARVIS ещё не готов, сэр.")
        return

    provider = "облачный (FreeLLM)" if _router.jarvis.config.get("LLM_PROVIDER") == "cloud" else "локальный (llama.cpp)"
    ai_mode = "ВКЛ" if _router.modes.ai_mode else "ВЫКЛ"

    text = (
        f"📊 <b>Статус JARVIS</b>\n\n"
        f"• Режим ИИ: <b>{ai_mode}</b>\n"
        f"• Провайдер LLM: <b>{provider}</b>\n"
        f"• Плагинов загружено: <b>{len(_router.plugin_loader.plugins)}</b>\n"
        f"• Время: <b>{datetime.now().strftime('%H:%M:%S')}</b>"
    )
    send_message(chat_id, text, parse_mode="HTML")


def handle_ai(chat_id, args):
    if not _router:
        send_message(chat_id, "⚠️ JARVIS ещё не готов, сэр.")
        return

    if not args:
        state = "ВКЛ" if _router.modes.ai_mode else "ВЫКЛ"
        send_message(chat_id, f"Режим ИИ сейчас: <b>{state}</b>\nИспользуйте: /ai on или /ai off", parse_mode="HTML")
        return

    arg = args[0].lower()
    if arg in ("on", "вкл", "включить", "1", "true"):
        _router.modes.enable_ai()
        send_message(chat_id, "✅ Режим ИИ включён. Теперь можно общаться.")
    elif arg in ("off", "выкл", "выключить", "0", "false"):
        _router.modes.disable_ai()
        send_message(chat_id, "✅ Режим ИИ выключен. Только команды.")
    else:
        send_message(chat_id, "Используйте: /ai on или /ai off")


def handle_update(chat_id):
    if not _router:
        send_message(chat_id, "⚠️ JARVIS ещё не готов, сэр.")
        return

    from core.updater import JarvisUpdater
    try:
        update = JarvisUpdater().check()
        if not update:
            send_message(chat_id, "✅ Обновлений не найдено. Уже самая новая версия.")
        else:
            text = (
                f"🔄 Доступно обновление версии <b>{update['version']}</b>\n\n"
                f"<b>Файлов:</b> {len(update.get('files', []))}\n"
                f"<b>Изменений:</b> {len(update.get('changelog', []))}\n\n"
                "Скажите «установи обновление» голосом или используйте веб-интерфейс."
            )
            send_message(chat_id, text, parse_mode="HTML")
    except Exception as e:
        send_message(chat_id, f"❌ Ошибка проверки обновлений: {e}")


def handle_restart(chat_id):
    send_message(chat_id, "🔄 Перезапускаю JARVIS...")
    # Перезапуск выполняется в основном процессе — бот только уведомляет
    try:
        from core.restart import restart_jarvis
        restart_jarvis()
    except Exception as e:
        send_message(chat_id, f"❌ Ошибка перезапуска: {e}")


def handle_plugins(chat_id):
    if not _router:
        send_message(chat_id, "⚠️ JARVIS ещё не готов, сэр.")
        return

    names = [p.PLUGIN_NAME for p in _router.plugin_loader.plugins]
    if not names:
        send_message(chat_id, "Плагины не найдены.")
        return

    text = "🔌 <b>Плагины:</b>\n" + "\n".join(f"• {n}" for n in names)
    send_message(chat_id, text, parse_mode="HTML")


def handle_text(chat_id, text):
    """Обработать произвольный текст через роутер JARVIS."""
    if not _router:
        send_message(chat_id, "⚠️ JARVIS ещё не готов, сэр.")
        return

    try:
        response = _router.process_text(text)
        if response:
            send_message(chat_id, response)
        else:
            send_message(chat_id, "Команда выполнена, сэр.")
    except Exception as e:
        print("TELEGRAM PROCESS ERROR:", e)
        send_message(chat_id, f"❌ Ошибка при обработке запроса: {e}")


# -------------------------
# ДИСПЕТЧЕР
# -------------------------

def dispatch(chat_id, text):
    text = (text or "").strip()

    if text.startswith("/"):
        parts = text[1:].split(None, 1)
        cmd = parts[0].lower()
        args = parts[1].split() if len(parts) > 1 else []

        if cmd in ("start", "help"):
            handle_start(chat_id)
        elif cmd == "status":
            handle_status(chat_id)
        elif cmd == "ai":
            handle_ai(chat_id, args)
        elif cmd == "update":
            handle_update(chat_id)
        elif cmd == "restart":
            handle_restart(chat_id)
        elif cmd == "plugins":
            handle_plugins(chat_id)
        else:
            send_message(chat_id, "Неизвестная команда. Напишите /help для справки.")
    else:
        handle_text(chat_id, text)


# -------------------------
# LONG POLLING
# -------------------------

def poll_once():
    global _offset
    try:
        params = {"timeout": 25, "offset": _offset + 1, "limit": 100}
        resp = _session.get(f"{API_URL}/getUpdates", params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        for update in data.get("result", []):
            _offset = update["update_id"]

            if "message" in update:
                msg = update["message"]
                chat_id = msg["chat"]["id"]
                user_id = msg.get("from", {}).get("id")
                text = msg.get("text", "")

                if not is_allowed(user_id, text):
                    send_message(chat_id, "⛔ Доступ запрещён. Обратитесь к владельцу бота.")
                    continue

                dispatch(chat_id, text)

            elif "callback_query" in update:
                cq = update["callback_query"]
                chat_id = cq["message"]["chat"]["id"]
                user_id = cq.get("from", {}).get("id")
                data_cb = cq.get("data", "")

                if not is_allowed(user_id, data_cb):
                    answer_callback_query(cq["id"], "Доступ запрещён")
                    continue

                answer_callback_query(cq["id"])
                dispatch(chat_id, data_cb)

    except requests.exceptions.ReadTimeout:
        pass  # normal for long polling
    except Exception as e:
        print("TELEGRAM POLL ERROR:", e)


def bot_loop():
    print("TELEGRAM BOT: запущен long polling...")
    while not _stop_event.is_set():
        poll_once()
        time.sleep(0.5)


# -------------------------
# ПУБЛИЧНЫЙ API
# -------------------------

def start(router):
    """Запустить бота в отдельном потоке. Вызывается из main.py."""
    global _router, _bot_thread
    _router = router

    if not TELEGRAM_ENABLED:
        print("TELEGRAM BOT: отключён в настройках (TELEGRAM_ENABLED=False)")
        return None

    if not BOT_TOKEN:
        print("TELEGRAM BOT: TELEGRAM_BOT_TOKEN не задан — бот не запущен")
        return None

    _stop_event.clear()
    _bot_thread = threading.Thread(target=bot_loop, daemon=True, name="telegram-bot")
    _bot_thread.start()
    print("TELEGRAM BOT: запущен")
    return _bot_thread


def stop():
    """Остановить бота."""
    global _bot_thread
    _stop_event.set()
    if _bot_thread and _bot_thread.is_alive():
        _bot_thread.join(timeout=5)
    print("TELEGRAM BOT: остановлен")


if __name__ == "__main__":
    if not BOT_TOKEN:
        print("❌ Установите TELEGRAM_BOT_TOKEN в core/config.py или через переменную окружения")
        print("Пример в config.py: TELEGRAM_BOT_TOKEN = \"123456:ABC-DEF\"")
        print("Опционально: TELEGRAM_ALLOWED_IDS = \"123456789,987654321\"")
        print("Опционально: TELEGRAM_CONTROL_KEY = \"jarvis:on\"")
        sys.exit(1)

    print("TELEGRAM BOT: standalone режим (без подключения к JARVIS)")
    print("Команды доступны, но обработка текстов требует подключения к роутеру.")
    try:
        while True:
            poll_once()
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n🤖 TELEGRAM BOT: остановлен пользователем")
