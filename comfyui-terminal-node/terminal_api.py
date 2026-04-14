"""
ComfyUI Terminal Node — API маршруты для интерактивного терминала.
Добавляет REST API эндпоинты в сервер ComfyUI.
"""

import json
import os
from aiohttp import web

from .terminal_node import get_or_create_session, TERMINAL_SESSIONS


def setup_terminal_routes(app):
    """Регистрирует API маршруты для терминала."""

    @app.routes.post("/terminal/execute")
    async def terminal_execute(request):
        """Выполняет команду в указанной сессии."""
        try:
            data = await request.json()
            command = data.get("command", "")
            session_id = data.get("session_id", "interactive")
            working_dir = data.get("working_directory", "")
            timeout = data.get("timeout", 30)

            if not command.strip():
                return web.json_response({"error": "Empty command"}, status=400)

            wd = working_dir if working_dir.strip() else None
            session = get_or_create_session(session_id, wd)

            if wd and os.path.isdir(wd):
                session.working_dir = wd

            result = session.execute(command, timeout=timeout)

            return web.json_response({
                "command": result["command"],
                "stdout": result["stdout"],
                "stderr": result["stderr"],
                "return_code": result["return_code"],
                "working_dir": session.working_dir,
                "timestamp": result["timestamp"],
            })
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    @app.routes.get("/terminal/history/{session_id}")
    async def terminal_history(request):
        """Возвращает историю команд сессии."""
        try:
            session_id = request.match_info["session_id"]
            last_n = int(request.query.get("last_n", "50"))

            session = get_or_create_session(session_id)
            history = session.get_history(last_n)

            return web.json_response({
                "session_id": session_id,
                "working_dir": session.working_dir,
                "history": history,
            })
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    @app.routes.get("/terminal/sessions")
    async def terminal_sessions(request):
        """Возвращает список активных сессий."""
        try:
            sessions = {}
            for sid, session in TERMINAL_SESSIONS.items():
                sessions[sid] = {
                    "working_dir": session.working_dir,
                    "history_count": len(session.history),
                    "is_alive": session.is_alive,
                }
            return web.json_response({"sessions": sessions})
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    @app.routes.post("/terminal/clear/{session_id}")
    async def terminal_clear(request):
        """Очищает историю сессии."""
        try:
            session_id = request.match_info["session_id"]
            if session_id in TERMINAL_SESSIONS:
                TERMINAL_SESSIONS[session_id].clear_history()
                return web.json_response({"status": "cleared", "session_id": session_id})
            return web.json_response({"error": "Session not found"}, status=404)
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    @app.routes.delete("/terminal/session/{session_id}")
    async def terminal_delete_session(request):
        """Удаляет сессию."""
        try:
            session_id = request.match_info["session_id"]
            if session_id in TERMINAL_SESSIONS:
                del TERMINAL_SESSIONS[session_id]
                return web.json_response({"status": "deleted", "session_id": session_id})
            return web.json_response({"error": "Session not found"}, status=404)
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    @app.routes.post("/terminal/cwd")
    async def terminal_set_cwd(request):
        """Устанавливает рабочую директорию для сессии."""
        try:
            data = await request.json()
            session_id = data.get("session_id", "interactive")
            new_cwd = data.get("working_directory", "")

            if not new_cwd or not os.path.isdir(new_cwd):
                return web.json_response({"error": f"Invalid directory: {new_cwd}"}, status=400)

            session = get_or_create_session(session_id)
            session.working_dir = os.path.normpath(new_cwd)

            return web.json_response({
                "status": "ok",
                "working_dir": session.working_dir,
            })
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    @app.routes.post("/terminal/autocomplete")
    async def terminal_autocomplete(request):
        """Простое автодополнение путей и команд."""
        try:
            data = await request.json()
            partial = data.get("partial", "")
            session_id = data.get("session_id", "interactive")

            session = get_or_create_session(session_id)
            suggestions = []

            # Автодополнение путей
            if partial:
                base_path = os.path.join(session.working_dir, partial)
                parent = os.path.dirname(base_path)
                prefix = os.path.basename(base_path)

                if os.path.isdir(parent):
                    for entry in os.listdir(parent):
                        if entry.lower().startswith(prefix.lower()):
                            full = os.path.join(parent, entry)
                            if os.path.isdir(full):
                                suggestions.append(entry + "/")
                            else:
                                suggestions.append(entry)

            return web.json_response({
                "suggestions": suggestions[:20],
                "partial": partial,
            })
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)


# Точка входа для ComfyUI — вызывается при загрузке расширения
WEB_DIRECTORY = None

def setup_routes(app):
    """Вызывается ComfyUI для регистрации маршрутов."""
    setup_terminal_routes(app)
