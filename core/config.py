import os
import re

# Load defaults from template
from .config_template import *  # noqa: F401,F403

# Path to user config (now placed in project root)
_USER_CONFIG_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "jarvis_config.py"))


def _ensure_user_config():
    """Create a user config file in the project root from the template if it doesn't exist."""
    if not os.path.exists(_USER_CONFIG_PATH):
        # Copy the template file content
        template_path = os.path.abspath(__file__).replace('config.py', 'config_template.py')
        try:
            with open(template_path, "r", encoding="utf-8") as src, open(_USER_CONFIG_PATH, "w", encoding="utf-8") as dst:
                dst.write(src.read())
            print("Created default user config at", _USER_CONFIG_PATH)
        except Exception as e:
            print("Failed to create user config:", e)


# Ensure user config exists
_ensure_user_config()

# Load user overrides if present
if os.path.exists(_USER_CONFIG_PATH):
    try:
        with open(_USER_CONFIG_PATH, "r", encoding="utf-8") as f:
            exec(f.read(), globals())
    except Exception as e:
        print("Error loading user config:", e)


# ===== АВТОВЫБОР МИКРОФОНА ПРИ ПЕРВОМ ЗАПУСКЕ =====
def _auto_select_microphone():
    """Если MICROPHONE_NAME пуст — выбрать устройство ввода по умолчанию
    и сохранить его имя в jarvis_config.py."""
    if globals().get("MICROPHONE_NAME"):
        return
    try:
        import sounddevice as sd
        device = sd.query_devices(kind="input")
        name = device["name"] if device else ""
    except Exception as e:
        print("[MIC] Автовыбор микрофона пока недоступен:", e)
        return
    if not name:
        return
    globals()["MICROPHONE_NAME"] = name
    try:
        with open(_USER_CONFIG_PATH, "r", encoding="utf-8") as f:
            content = f.read()
        new_line = 'MICROPHONE_NAME = "%s"' % name.replace('"', "'")
        content, count = re.subn(
            r"^MICROPHONE_NAME\s*=[^\n]*", new_line, content, count=1, flags=re.M
        )
        if count == 0:
            content += f"\n{new_line}\n"
        with open(_USER_CONFIG_PATH, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[MIC] Микрофон выбран автоматически: {name} (сохранено в jarvis_config.py)")
    except Exception as e:
        print("Не удалось сохранить имя микрофона:", e)


_auto_select_microphone()
