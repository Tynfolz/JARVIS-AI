# JARVIS plugins

Плагины голосового ассистента JARVIS. Каждый файл — отдельный плагин: ловит голосовые фразы и выполняет действие. Системные плагины живут в репозитории [Tynfolz/JARVIS-AI](https://github.com/Tynfolz/JARVIS-AI) в `plugins/system/`, здесь — только пользовательские.

## Плагины

| Плагин | Что делает |
|---|---|
| `brave.py` | Открывает браузер Brave по голосовой команде |
| `discord.py` | Открывает Discord |
| `dota.py` | Запускает Dota 2 через Steam (`steam://run/570`) |
| `open_trash.py` | Открывает Корзину Windows |
| `powershell.py` | Открывает окно PowerShell |
| `spotify.py` | Управление Spotify: медиаклавиши, громкость (pycaw), работа с окном плеера |
| `spicetify_bridge.py` | Spicetify-мост для Spotify: поиск и воспроизведение треков, плейлисты, «Любимые», «что сейчас играет» через WebSocket-сервер (127.0.0.1:18765) |
| `steam.py` | Открывает клиент Steam |
| `telegram_bot.py` | Telegram-бот: переписка с JARVIS и голосовые сообщения из мессенджера |
| `websites.py` | Открывает частые сайты по фразам: YouTube, Google, ChatGPT, Дневник.ру, Trudvsem и др. |

## Формат плагина

```python
PHRASES = ["открой ютуб", "запусти ютуб"]  # голосовые фразы-триггеры

def run(jarvis, text):
    jarvis.open.program("...")  # действие
    return True
```

Загрузчик (`core/plugin_loader.py`) рекурсивно сканирует папку `plugins/`, поэтому файлы можно класть и напрямую в корень, и в подпапки.