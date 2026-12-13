PHRASES = [
    "переключи ии на облако", "включи облачный ии", "ии в облаке",
    "переключи ии на локаль", "включи локальный ии", "ии локально",
    "какой провайдер ии", "кто отвечает за ии", "где ии",
    "настрой облачный ии", "установи ключ ии", "ключ api ии",
]

PRIORITY = 50


def run(jarvis, text):
    from ai import llm

    text = text.lower().strip()

    if any(t in text for t in ("какой провайдер ии", "кто отвечает за ии", "где ии")):
        provider = llm.current_provider()
        name = "облачный (FreeLLM)" if provider == "cloud" else "локальный (llama.cpp)"
        jarvis.say(f"Сейчас используется {name} ИИ, сэр.")
        return True

    if any(t in text for t in ("переключи ии на облако", "включи облачный ии", "ии в облаке")):
        llm.set_provider("cloud")
        jarvis.say("Переключился на облачный ИИ, сэр. Нужно указать API ключ, если ещё не сделали.")
        return True

    if any(t in text for t in ("переключи ии на локаль", "включи локальный ии", "ии локально")):
        llm.set_provider("local")
        jarvis.say("Переключился на локальный ИИ, сэр.")
        return True

    if any(t in text for t in ("настрой облачный ии", "установи ключ ии", "ключ api ии")):
        jarvis.say("Отправьте API ключ в настройках или скажите: переключи ии на облако.")
        return True

    return False
