"""
ComfyUI Terminal Node — серверная часть.
Предоставляет ноды для выполнения команд терминала прямо из ComfyUI.
"""

import subprocess
import os
import sys
import threading
import time
import json
import queue
from pathlib import Path

# Глобальное хранилище сессий терминала
TERMINAL_SESSIONS = {}


class TerminalSession:
    """Управляет интерактивной сессией терминала."""

    def __init__(self, session_id, working_dir=None):
        self.session_id = session_id
        self.working_dir = working_dir or os.getcwd()
        self.history = []
        self.env = os.environ.copy()
        self.is_alive = True

    def execute(self, command, timeout=30):
        """Выполняет команду и возвращает результат."""
        result = {
            "command": command,
            "stdout": "",
            "stderr": "",
            "return_code": -1,
            "working_dir": self.working_dir,
            "timestamp": time.time(),
        }

        try:
            # Обработка команды cd
            if command.strip().startswith("cd "):
                new_dir = command.strip()[3:].strip().strip('"').strip("'")
                new_path = os.path.normpath(os.path.join(self.working_dir, new_dir))
                if os.path.isdir(new_path):
                    self.working_dir = new_path
                    result["stdout"] = f"Changed directory to: {new_path}"
                    result["return_code"] = 0
                else:
                    result["stderr"] = f"Directory not found: {new_path}"
                    result["return_code"] = 1
                self.history.append(result)
                return result

            # Определяем shell в зависимости от ОС
            if sys.platform == "win32":
                shell_cmd = ["cmd.exe", "/c", command]
            else:
                shell_cmd = ["/bin/bash", "-c", command]

            process = subprocess.Popen(
                shell_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=self.working_dir,
                env=self.env,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

            try:
                stdout, stderr = process.communicate(timeout=timeout)
                result["stdout"] = stdout
                result["stderr"] = stderr
                result["return_code"] = process.returncode
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
                result["stdout"] = stdout
                result["stderr"] = f"Command timed out after {timeout} seconds.\n{stderr}"
                result["return_code"] = -1

        except Exception as e:
            result["stderr"] = f"Error executing command: {str(e)}"
            result["return_code"] = -1

        self.history.append(result)
        return result

    def get_history(self, last_n=50):
        """Возвращает последние N записей истории."""
        return self.history[-last_n:]

    def clear_history(self):
        """Очищает историю."""
        self.history.clear()


def get_or_create_session(session_id="default", working_dir=None):
    """Получает существующую или создаёт новую сессию."""
    if session_id not in TERMINAL_SESSIONS:
        TERMINAL_SESSIONS[session_id] = TerminalSession(session_id, working_dir)
    return TERMINAL_SESSIONS[session_id]


class TerminalExecute:
    """
    Нода для выполнения одной команды в терминале.
    Поддерживает сессии — рабочая директория сохраняется между вызовами.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "command": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "Введите команду терминала...",
                }),
            },
            "optional": {
                "session_id": ("STRING", {
                    "default": "default",
                    "placeholder": "ID сессии терминала",
                }),
                "working_directory": ("STRING", {
                    "default": "",
                    "placeholder": "Рабочая директория (оставьте пустым для текущей)",
                }),
                "timeout": ("INT", {
                    "default": 30,
                    "min": 1,
                    "max": 300,
                    "step": 1,
                }),
                "trigger": ("*",),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "INT", "STRING",)
    RETURN_NAMES = ("stdout", "stderr", "return_code", "full_output",)
    FUNCTION = "execute_command"
    CATEGORY = "🖥️ Terminal"
    OUTPUT_NODE = True

    def execute_command(self, command, session_id="default", working_directory="", timeout=30, trigger=None):
        if not command.strip():
            return ("", "No command provided", -1, "No command provided",)

        wd = working_directory if working_directory.strip() else None
        session = get_or_create_session(session_id, wd)

        # Если указана рабочая директория и она отличается — обновляем
        if wd and os.path.isdir(wd):
            session.working_dir = wd

        result = session.execute(command, timeout=timeout)

        # Формируем полный вывод в стиле терминала
        full_output_parts = [
            f"$ {result['command']}",
        ]
        if result["stdout"]:
            full_output_parts.append(result["stdout"].rstrip())
        if result["stderr"]:
            full_output_parts.append(f"[STDERR] {result['stderr'].rstrip()}")
        full_output_parts.append(f"[Exit code: {result['return_code']}]")
        full_output_parts.append(f"[CWD: {session.working_dir}]")

        full_output = "\n".join(full_output_parts)

        return (
            result["stdout"],
            result["stderr"],
            result["return_code"],
            full_output,
        )


class TerminalBatch:
    """
    Нода для выполнения нескольких команд последовательно.
    Каждая строка — отдельная команда.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "commands": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "Введите команды (каждая на новой строке)...",
                }),
            },
            "optional": {
                "session_id": ("STRING", {
                    "default": "default",
                }),
                "working_directory": ("STRING", {
                    "default": "",
                }),
                "timeout_per_command": ("INT", {
                    "default": 30,
                    "min": 1,
                    "max": 300,
                }),
                "stop_on_error": ("BOOLEAN", {
                    "default": False,
                }),
                "trigger": ("*",),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "INT",)
    RETURN_NAMES = ("full_output", "errors", "total_errors",)
    FUNCTION = "execute_batch"
    CATEGORY = "🖥️ Terminal"
    OUTPUT_NODE = True

    def execute_batch(self, commands, session_id="default", working_directory="",
                      timeout_per_command=30, stop_on_error=False, trigger=None):
        if not commands.strip():
            return ("No commands provided", "", 0,)

        wd = working_directory if working_directory.strip() else None
        session = get_or_create_session(session_id, wd)

        if wd and os.path.isdir(wd):
            session.working_dir = wd

        cmd_list = [line.strip() for line in commands.strip().split("\n") if line.strip() and not line.strip().startswith("#")]

        full_output_parts = []
        error_parts = []
        total_errors = 0

        for cmd in cmd_list:
            result = session.execute(cmd, timeout=timeout_per_command)

            full_output_parts.append(f"$ {cmd}")
            if result["stdout"]:
                full_output_parts.append(result["stdout"].rstrip())
            if result["stderr"]:
                full_output_parts.append(f"[STDERR] {result['stderr'].rstrip()}")
                error_parts.append(f"[{cmd}] {result['stderr'].rstrip()}")
            full_output_parts.append(f"[Exit: {result['return_code']}]")
            full_output_parts.append("")

            if result["return_code"] != 0:
                total_errors += 1
                if stop_on_error:
                    full_output_parts.append("⛔ Stopped due to error.")
                    break

        full_output = "\n".join(full_output_parts)
        errors = "\n".join(error_parts)

        return (full_output, errors, total_errors,)


class TerminalInteractive:
    """
    Интерактивная нода-терминал с виджетом в UI.
    Хранит историю команд и отображает вывод в реальном времени.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "command": ("STRING", {
                    "multiline": False,
                    "default": "",
                    "placeholder": "$ введите команду...",
                }),
            },
            "optional": {
                "session_id": ("STRING", {
                    "default": "interactive",
                }),
                "working_directory": ("STRING", {
                    "default": "",
                }),
                "timeout": ("INT", {
                    "default": 30,
                    "min": 1,
                    "max": 300,
                }),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    RETURN_TYPES = ("STRING", "STRING",)
    RETURN_NAMES = ("output", "working_directory",)
    FUNCTION = "run_interactive"
    CATEGORY = "🖥️ Terminal"
    OUTPUT_NODE = True

    def run_interactive(self, command, session_id="interactive", working_directory="",
                        timeout=30, unique_id=None):
        if not command.strip():
            return ("", "",)

        wd = working_directory if working_directory.strip() else None
        session = get_or_create_session(session_id, wd)

        if wd and os.path.isdir(wd):
            session.working_dir = wd

        result = session.execute(command, timeout=timeout)

        output_parts = []
        if result["stdout"]:
            output_parts.append(result["stdout"].rstrip())
        if result["stderr"]:
            output_parts.append(result["stderr"].rstrip())

        output = "\n".join(output_parts) if output_parts else "(no output)"

        return {
            "ui": {
                "text": [output],
                "command": [command],
                "return_code": [result["return_code"]],
                "working_dir": [session.working_dir],
            },
            "result": (output, session.working_dir,),
        }


class TerminalHistory:
    """
    Нода для просмотра истории команд сессии.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "session_id": ("STRING", {
                    "default": "default",
                }),
            },
            "optional": {
                "last_n": ("INT", {
                    "default": 20,
                    "min": 1,
                    "max": 200,
                }),
                "trigger": ("*",),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("history",)
    FUNCTION = "get_history"
    CATEGORY = "🖥️ Terminal"

    def get_history(self, session_id="default", last_n=20, trigger=None):
        session = get_or_create_session(session_id)
        history = session.get_history(last_n)

        if not history:
            return ("No command history.",)

        output_parts = []
        for entry in history:
            output_parts.append(f"$ {entry['command']}")
            if entry["stdout"]:
                output_parts.append(entry["stdout"].rstrip())
            if entry["stderr"]:
                output_parts.append(f"[STDERR] {entry['stderr'].rstrip()}")
            output_parts.append(f"[Exit: {entry['return_code']}]")
            output_parts.append("")

        return ("\n".join(output_parts),)


class TerminalEnvironment:
    """
    Нода для управления переменными окружения сессии.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "action": (["get", "set", "list", "delete"],),
            },
            "optional": {
                "session_id": ("STRING", {
                    "default": "default",
                }),
                "variable_name": ("STRING", {
                    "default": "",
                    "placeholder": "Имя переменной",
                }),
                "variable_value": ("STRING", {
                    "default": "",
                    "placeholder": "Значение переменной",
                }),
                "trigger": ("*",),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("result",)
    FUNCTION = "manage_env"
    CATEGORY = "🖥️ Terminal"

    def manage_env(self, action, session_id="default", variable_name="",
                   variable_value="", trigger=None):
        session = get_or_create_session(session_id)

        if action == "get":
            if not variable_name:
                return ("Variable name required.",)
            value = session.env.get(variable_name, "(not set)")
            return (f"{variable_name}={value}",)

        elif action == "set":
            if not variable_name:
                return ("Variable name required.",)
            session.env[variable_name] = variable_value
            return (f"Set {variable_name}={variable_value}",)

        elif action == "delete":
            if not variable_name:
                return ("Variable name required.",)
            if variable_name in session.env:
                del session.env[variable_name]
                return (f"Deleted {variable_name}",)
            return (f"{variable_name} not found.",)

        elif action == "list":
            env_list = [f"{k}={v}" for k, v in sorted(session.env.items())]
            return ("\n".join(env_list),)

        return ("Unknown action.",)


class TerminalFileOps:
    """
    Нода для быстрых файловых операций без написания команд.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "operation": (["list_dir", "read_file", "write_file", "file_info", "find_files"],),
            },
            "optional": {
                "path": ("STRING", {
                    "default": ".",
                    "placeholder": "Путь к файлу/директории",
                }),
                "content": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "Содержимое для записи (для write_file)",
                }),
                "pattern": ("STRING", {
                    "default": "*",
                    "placeholder": "Паттерн поиска (для find_files)",
                }),
                "session_id": ("STRING", {
                    "default": "default",
                }),
                "trigger": ("*",),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("result",)
    FUNCTION = "file_operation"
    CATEGORY = "🖥️ Terminal"

    def file_operation(self, operation, path=".", content="", pattern="*",
                       session_id="default", trigger=None):
        session = get_or_create_session(session_id)
        full_path = os.path.normpath(os.path.join(session.working_dir, path))

        try:
            if operation == "list_dir":
                if not os.path.isdir(full_path):
                    return (f"Not a directory: {full_path}",)
                entries = []
                for entry in sorted(os.listdir(full_path)):
                    entry_path = os.path.join(full_path, entry)
                    if os.path.isdir(entry_path):
                        entries.append(f"📁 {entry}/")
                    else:
                        size = os.path.getsize(entry_path)
                        entries.append(f"📄 {entry} ({self._format_size(size)})")
                return ("\n".join(entries) if entries else "(empty directory)",)

            elif operation == "read_file":
                if not os.path.isfile(full_path):
                    return (f"File not found: {full_path}",)
                with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                    return (f.read(),)

            elif operation == "write_file":
                os.makedirs(os.path.dirname(full_path), exist_ok=True)
                with open(full_path, "w", encoding="utf-8") as f:
                    f.write(content)
                return (f"Written {len(content)} bytes to {full_path}",)

            elif operation == "file_info":
                if not os.path.exists(full_path):
                    return (f"Path not found: {full_path}",)
                stat = os.stat(full_path)
                info = [
                    f"Path: {full_path}",
                    f"Type: {'Directory' if os.path.isdir(full_path) else 'File'}",
                    f"Size: {self._format_size(stat.st_size)}",
                    f"Modified: {time.ctime(stat.st_mtime)}",
                    f"Created: {time.ctime(stat.st_ctime)}",
                ]
                return ("\n".join(info),)

            elif operation == "find_files":
                from pathlib import Path as P
                matches = list(P(full_path).rglob(pattern))
                if not matches:
                    return (f"No files matching '{pattern}' in {full_path}",)
                result = [str(m.relative_to(full_path)) for m in matches[:100]]
                header = f"Found {len(matches)} files (showing first {min(len(matches), 100)}):\n"
                return (header + "\n".join(result),)

        except Exception as e:
            return (f"Error: {str(e)}",)

        return ("Unknown operation.",)

    @staticmethod
    def _format_size(size):
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
