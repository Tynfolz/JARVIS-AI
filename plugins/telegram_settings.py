PHRASES = [
    "настрой телеграм", "настройки телеграм бота", "конфиг телеграм",
    "токен телеграм", "айди телеграм", "ключ телеграм",
    "выключи телеграм", "включи телеграм", "бот телеграм выкл", "бот телеграм вкл"
]


def run(jarvis, text):
    from core import config
    text = text.lower()

    # Включение/выключение бота
    if "выключи" in text and ("телеграм" in text or "бот" in text):
        config.set_config("TELEGRAM_ENABLED", False)
        jarvis.say("Telegram-бот выключен. Перезапустите Джарвис для применения.")
        return True

    if "включи" in text and ("телеграм" in text or "бот" in text):
        config.set_config("TELEGRAM_ENABLED", True)
        jarvis.say("Telegram-бот включен. Перезапустите Джарвис для применения.")
        return True

    if "бот" in text and ("выкл" in text or "отключи" in text):
        config.set_config("TELEGRAM_ENABLED", False)
        jarvis.say("Telegram-бот выключен. Перезапустите Джарвис для применения.")
        return True

    if "бот" in text and ("вкл" in text or "включи" in text):
        config.set_config("TELEGRAM_ENABLED", True)
        jarvis.say("Telegram-бот включен. Перезапустите Джарвис для применения.")
        return True

    if "токен" in text:
        # Извлекаем токен после слова "токен"
        parts = text.split("токен", 1)
        if len(parts) > 1:
            token = parts[1].strip()
            if token:
                config.set_config("TELEGRAM_BOT_TOKEN", token)
                jarvis.say("Токен Telegram бота обновлён")
                return True
        jarvis.say("Скажите: настрой телеграм токен ваш_токен_от_ботфазер")
        return True

    if "айди" in text or "айдишник" in text or "пользовател" in text:
        parts = text.split("айди", 1)
        if len(parts) < 2:
            parts = text.split("пользовател", 1)
        if len(parts) > 1:
            ids = parts[1].strip()
            if ids:
                config.set_config("TELEGRAM_ALLOWED_IDS", ids)
                jarvis.say("Разрешённые ID обновлены")
                return True
        jarvis.say("Скажите: настрой телеграм айди 123456789,987654321")
        return True

    if "ключ" in text:
        parts = text.split("ключ", 1)
        if len(parts) > 1:
            key = parts[1].strip()
            if key:
                config.set_config("TELEGRAM_CONTROL_KEY", key)
                jarvis.say("Специальный ключ управления обновлён")
                return True
        jarvis.say("Скажите: настрой телеграм ключ jarvis:on")
        return True

    # Показать текущие настройки
    enabled = config.TELEGRAM_ENABLED
    token = config.TELEGRAM_BOT_TOKEN
    ids = config.TELEGRAM_ALLOWED_IDS
    key = config.TELEGRAM_CONTROL_KEY

    status = "Настройки Telegram бота:\n"
    status += f"• Статус: {'включён' if enabled else 'выключен'}\n"
    status += f"• Токен: {'задан' if token else 'не задан'}\n"
    status += f"• Разрешённые ID: {ids if ids else 'всем (пусто)'}\n"
    status += f"• Ключ управления: {key if key else 'не задан'}"

    jarvis.say(status)
    return True