"""
ComfyUI Terminal Node
=====================
Плагин для ComfyUI, добавляющий полноценный терминал прямо в интерфейс.
Позволяет выполнять команды, управлять файлами и работать с окружением,
не покидая ComfyUI.

Автор: ComfyUI Terminal Node
Версия: 1.0.0
"""

from .terminal_node import (
    TerminalExecute,
    TerminalBatch,
    TerminalInteractive,
    TerminalHistory,
    TerminalEnvironment,
    TerminalFileOps,
)
from .terminal_api import setup_terminal_routes

# Маппинг классов нод для ComfyUI
NODE_CLASS_MAPPINGS = {
    "TerminalExecute": TerminalExecute,
    "TerminalBatch": TerminalBatch,
    "TerminalInteractive": TerminalInteractive,
    "TerminalHistory": TerminalHistory,
    "TerminalEnvironment": TerminalEnvironment,
    "TerminalFileOps": TerminalFileOps,
}

# Отображаемые имена нод в UI
NODE_DISPLAY_NAME_MAPPINGS = {
    "TerminalExecute": "🖥️ Terminal Execute",
    "TerminalBatch": "🖥️ Terminal Batch",
    "TerminalInteractive": "🖥️ Terminal Interactive",
    "TerminalHistory": "📜 Terminal History",
    "TerminalEnvironment": "🌍 Terminal Environment",
    "TerminalFileOps": "📁 Terminal File Ops",
}

# Путь к JS-расширениям для фронтенда
WEB_DIRECTORY = "./js"

# Версия плагина
__version__ = "1.0.0"

# Список экспортируемых символов
__all__ = [
    "NODE_CLASS_MAPPINGS",
    "NODE_DISPLAY_NAME_MAPPINGS",
    "WEB_DIRECTORY",
]

print(f"\033[92m[Terminal Node] ✅ Loaded v{__version__} — 6 nodes registered\033[0m")
