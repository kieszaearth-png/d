/**
 * ComfyUI Terminal Node — Фронтенд-расширение.
 * Добавляет интерактивный виджет терминала в ноды ComfyUI.
 * 
 * Поддерживает:
 * - Ввод и выполнение команд через API
 * - Историю команд (стрелки вверх/вниз)
 * - Автодополнение (Tab)
 * - Цветной вывод
 * - Копирование вывода
 * - Очистку терминала
 */

import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

// ============================================================
// Стили терминала
// ============================================================
const TERMINAL_CSS = `
.terminal-widget-container {
    background: #1a1a2e;
    border: 1px solid #16213e;
    border-radius: 8px;
    overflow: hidden;
    font-family: 'Cascadia Code', 'Fira Code', 'JetBrains Mono', 'Consolas', 'Monaco', monospace;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5);
}

.terminal-header {
    background: linear-gradient(135deg, #16213e 0%, #0f3460 100%);
    padding: 6px 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid #1a1a3e;
    user-select: none;
}

.terminal-header-left {
    display: flex;
    align-items: center;
    gap: 8px;
}

.terminal-dots {
    display: flex;
    gap: 6px;
}

.terminal-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    cursor: pointer;
    transition: opacity 0.2s;
}

.terminal-dot:hover {
    opacity: 0.8;
}

.terminal-dot-red { background: #ff5f56; }
.terminal-dot-yellow { background: #ffbd2e; }
.terminal-dot-green { background: #27c93f; }

.terminal-title {
    color: #a0a0b0;
    font-size: 11px;
    font-weight: 500;
    letter-spacing: 0.5px;
}

.terminal-header-right {
    display: flex;
    gap: 4px;
}

.terminal-btn {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: #a0a0b0;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 10px;
    cursor: pointer;
    transition: all 0.2s;
    font-family: inherit;
}

.terminal-btn:hover {
    background: rgba(255, 255, 255, 0.15);
    color: #e0e0f0;
}

.terminal-output {
    padding: 8px 12px;
    min-height: 150px;
    max-height: 400px;
    overflow-y: auto;
    overflow-x: hidden;
    color: #e0e0e0;
    font-size: 12px;
    line-height: 1.5;
    white-space: pre-wrap;
    word-wrap: break-word;
    scrollbar-width: thin;
    scrollbar-color: #333355 #1a1a2e;
}

.terminal-output::-webkit-scrollbar {
    width: 6px;
}

.terminal-output::-webkit-scrollbar-track {
    background: #1a1a2e;
}

.terminal-output::-webkit-scrollbar-thumb {
    background: #333355;
    border-radius: 3px;
}

.terminal-output::-webkit-scrollbar-thumb:hover {
    background: #444466;
}

.terminal-line {
    margin: 1px 0;
}

.terminal-line-command {
    color: #64ffda;
}

.terminal-line-stdout {
    color: #e0e0e0;
}

.terminal-line-stderr {
    color: #ff6b6b;
}

.terminal-line-info {
    color: #7c7c9e;
    font-style: italic;
}

.terminal-line-success {
    color: #27c93f;
}

.terminal-line-error {
    color: #ff5f56;
}

.terminal-prompt-line {
    display: flex;
    align-items: center;
    padding: 0;
    margin: 0;
}

.terminal-prompt {
    color: #64ffda;
    font-weight: bold;
    white-space: nowrap;
    margin-right: 4px;
    font-size: 12px;
}

.terminal-input-area {
    display: flex;
    align-items: center;
    padding: 6px 12px;
    background: #0d0d1a;
    border-top: 1px solid #16213e;
}

.terminal-input-prompt {
    color: #64ffda;
    font-size: 12px;
    font-weight: bold;
    margin-right: 8px;
    white-space: nowrap;
    font-family: inherit;
}

.terminal-input {
    flex: 1;
    background: transparent;
    border: none;
    color: #e0e0e0;
    font-size: 12px;
    font-family: inherit;
    outline: none;
    caret-color: #64ffda;
    padding: 4px 0;
}

.terminal-input::placeholder {
    color: #4a4a6a;
}

.terminal-input::selection {
    background: rgba(100, 255, 218, 0.2);
}

.terminal-status-bar {
    display: flex;
    justify-content: space-between;
    padding: 3px 12px;
    background: #0f0f1e;
    border-top: 1px solid #16213e;
    font-size: 10px;
    color: #5a5a7a;
}

.terminal-status-cwd {
    max-width: 70%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.terminal-status-session {
    color: #4a4a6a;
}

.terminal-spinner {
    display: inline-block;
    animation: terminal-spin 1s linear infinite;
    color: #ffbd2e;
}

@keyframes terminal-spin {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
}

.terminal-autocomplete {
    position: absolute;
    background: #16213e;
    border: 1px solid #1a1a3e;
    border-radius: 4px;
    max-height: 150px;
    overflow-y: auto;
    z-index: 1000;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
}

.terminal-autocomplete-item {
    padding: 4px 12px;
    color: #e0e0e0;
    font-size: 11px;
    cursor: pointer;
    font-family: 'Cascadia Code', 'Consolas', monospace;
}

.terminal-autocomplete-item:hover,
.terminal-autocomplete-item.selected {
    background: rgba(100, 255, 218, 0.1);
    color: #64ffda;
}
`;

// ============================================================
// Вспомогательные функции
// ============================================================

function injectCSS() {
    if (document.getElementById("terminal-node-styles")) return;
    const style = document.createElement("style");
    style.id = "terminal-node-styles";
    style.textContent = TERMINAL_CSS;
    document.head.appendChild(style);
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function shortenPath(path, maxLen = 40) {
    if (!path || path.length <= maxLen) return path;
    const parts = path.replace(/\\/g, "/").split("/");
    if (parts.length <= 2) return path;
    return parts[0] + "/.../" + parts.slice(-2).join("/");
}

// ============================================================
// Класс интерактивного терминала
// ============================================================

class TerminalWidget {
    constructor(node, sessionId = "interactive") {
        this.node = node;
        this.sessionId = sessionId;
        this.commandHistory = [];
        this.historyIndex = -1;
        this.isExecuting = false;
        this.currentDir = "";
        this.outputLines = [];

        this.element = null;
        this.outputEl = null;
        this.inputEl = null;
        this.cwdEl = null;

        this._build();
    }

    _build() {
        const container = document.createElement("div");
        container.className = "terminal-widget-container";

        // Заголовок
        const header = document.createElement("div");
        header.className = "terminal-header";

        const headerLeft = document.createElement("div");
        headerLeft.className = "terminal-header-left";

        const dots = document.createElement("div");
        dots.className = "terminal-dots";

        const dotRed = document.createElement("div");
        dotRed.className = "terminal-dot terminal-dot-red";
        dotRed.title = "Закрыть сессию";
        dotRed.onclick = () => this._clearSession();

        const dotYellow = document.createElement("div");
        dotYellow.className = "terminal-dot terminal-dot-yellow";
        dotYellow.title = "Очистить вывод";
        dotYellow.onclick = () => this._clearOutput();

        const dotGreen = document.createElement("div");
        dotGreen.className = "terminal-dot terminal-dot-green";
        dotGreen.title = "Новая сессия";
        dotGreen.onclick = () => this._newSession();

        dots.append(dotRed, dotYellow, dotGreen);

        const title = document.createElement("span");
        title.className = "terminal-title";
        title.textContent = "Terminal";

        headerLeft.append(dots, title);

        const headerRight = document.createElement("div");
        headerRight.className = "terminal-header-right";

        const copyBtn = document.createElement("button");
        copyBtn.className = "terminal-btn";
        copyBtn.textContent = "📋 Copy";
        copyBtn.onclick = () => this._copyOutput();

        const clearBtn = document.createElement("button");
        clearBtn.className = "terminal-btn";
        clearBtn.textContent = "🗑️ Clear";
        clearBtn.onclick = () => this._clearOutput();

        headerRight.append(copyBtn, clearBtn);
        header.append(headerLeft, headerRight);

        // Область вывода
        const output = document.createElement("div");
        output.className = "terminal-output";
        this.outputEl = output;

        // Приветственное сообщение
        this._appendLine("Welcome to ComfyUI Terminal Node v1.0.0", "info");
        this._appendLine('Type commands below. Use ↑↓ for history, Tab for autocomplete.', "info");
        this._appendLine("─".repeat(50), "info");

        // Область ввода
        const inputArea = document.createElement("div");
        inputArea.className = "terminal-input-area";

        const prompt = document.createElement("span");
        prompt.className = "terminal-input-prompt";
        prompt.textContent = "❯";

        const input = document.createElement("input");
        input.className = "terminal-input";
        input.type = "text";
        input.placeholder = "Enter command...";
        input.spellcheck = false;
        input.autocomplete = "off";
        this.inputEl = input;

        input.addEventListener("keydown", (e) => this._handleKeyDown(e));
        input.addEventListener("input", () => this._handleInput());

        inputArea.append(prompt, input);

        // Статус-бар
        const statusBar = document.createElement("div");
        statusBar.className = "terminal-status-bar";

        const cwdSpan = document.createElement("span");
        cwdSpan.className = "terminal-status-cwd";
        cwdSpan.textContent = "📁 Loading...";
        this.cwdEl = cwdSpan;

        const sessionSpan = document.createElement("span");
        sessionSpan.className = "terminal-status-session";
        sessionSpan.textContent = `Session: ${this.sessionId}`;

        statusBar.append(cwdSpan, sessionSpan);

        // Собираем всё вместе
        container.append(header, output, inputArea, statusBar);
        this.element = container;

        // Загружаем текущую директорию
        this._loadSessionInfo();
    }

    async _loadSessionInfo() {
        try {
            const resp = await api.fetchApi("/terminal/sessions");
            if (resp.ok) {
                const data = await resp.json();
                const session = data.sessions?.[this.sessionId];
                if (session) {
                    this.currentDir = session.working_dir;
                    this._updateCwd();
                }
            }
        } catch (e) {
            // Сессия ещё не создана — это нормально
        }
    }

    _updateCwd() {
        if (this.cwdEl && this.currentDir) {
            this.cwdEl.textContent = `📁 ${shortenPath(this.currentDir)}`;
            this.cwdEl.title = this.currentDir;
        }
    }

    _appendLine(text, type = "stdout") {
        const line = document.createElement("div");
        line.className = `terminal-line terminal-line-${type}`;
        line.innerHTML = escapeHtml(text);
        this.outputEl.appendChild(line);
        this.outputLines.push({ text, type });
        this._scrollToBottom();
    }

    _scrollToBottom() {
        requestAnimationFrame(() => {
            this.outputEl.scrollTop = this.outputEl.scrollHeight;
        });
    }

    _clearOutput() {
        this.outputEl.innerHTML = "";
        this.outputLines = [];
        this._appendLine("Terminal cleared.", "info");
    }

    async _clearSession() {
        try {
            await api.fetchApi(`/terminal/clear/${this.sessionId}`, { method: "POST" });
            this._clearOutput();
            this._appendLine("Session history cleared.", "info");
        } catch (e) {
            this._appendLine(`Error clearing session: ${e.message}`, "error");
        }
    }

    _newSession() {
        this.sessionId = `session_${Date.now()}`;
        this._clearOutput();
        this._appendLine(`New session created: ${this.sessionId}`, "success");
        this.commandHistory = [];
        this.historyIndex = -1;
    }

    _copyOutput() {
        const text = this.outputLines.map(l => l.text).join("\n");
        navigator.clipboard.writeText(text).then(() => {
            this._appendLine("📋 Output copied to clipboard.", "info");
        }).catch(() => {
            this._appendLine("Failed to copy to clipboard.", "error");
        });
    }

    async _handleKeyDown(e) {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            const command = this.inputEl.value.trim();
            if (command) {
                await this._executeCommand(command);
            }
        } else if (e.key === "ArrowUp") {
            e.preventDefault();
            this._navigateHistory(-1);
        } else if (e.key === "ArrowDown") {
            e.preventDefault();
            this._navigateHistory(1);
        } else if (e.key === "Tab") {
            e.preventDefault();
            await this._autocomplete();
        } else if (e.key === "c" && e.ctrlKey) {
            if (this.isExecuting) {
                this._appendLine("^C", "error");
                this.isExecuting = false;
            }
        } else if (e.key === "l" && e.ctrlKey) {
            e.preventDefault();
            this._clearOutput();
        }
    }

    _handleInput() {
        // Сброс индекса истории при ручном вводе
        this.historyIndex = -1;
    }

    _navigateHistory(direction) {
        if (this.commandHistory.length === 0) return;

        if (direction === -1) {
            // Вверх
            if (this.historyIndex < this.commandHistory.length - 1) {
                this.historyIndex++;
            }
        } else {
            // Вниз
            if (this.historyIndex > 0) {
                this.historyIndex--;
            } else {
                this.historyIndex = -1;
                this.inputEl.value = "";
                return;
            }
        }

        const idx = this.commandHistory.length - 1 - this.historyIndex;
        this.inputEl.value = this.commandHistory[idx] || "";
    }

    async _autocomplete() {
        const value = this.inputEl.value;
        if (!value) return;

        // Берём последнее слово для автодополнения
        const parts = value.split(/\s+/);
        const partial = parts[parts.length - 1];

        try {
            const resp = await api.fetchApi("/terminal/autocomplete", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    partial: partial,
                    session_id: this.sessionId,
                }),
            });

            if (resp.ok) {
                const data = await resp.json();
                if (data.suggestions && data.suggestions.length > 0) {
                    if (data.suggestions.length === 1) {
                        // Единственный вариант — подставляем
                        parts[parts.length - 1] = data.suggestions[0];
                        this.inputEl.value = parts.join(" ");
                    } else {
                        // Несколько вариантов — показываем
                        this._appendLine(`Suggestions: ${data.suggestions.join("  ")}`, "info");
                    }
                }
            }
        } catch (e) {
            // Автодополнение не критично
        }
    }

    async _executeCommand(command) {
        if (this.isExecuting) return;

        this.isExecuting = true;
        this.commandHistory.push(command);
        this.historyIndex = -1;
        this.inputEl.value = "";

        // Показываем команду
        const promptPrefix = shortenPath(this.currentDir, 25) || "~";
        this._appendLine(`${promptPrefix} ❯ ${command}`, "command");

        // Обработка локальных команд
        if (command === "clear" || command === "cls") {
            this._clearOutput();
            this.isExecuting = false;
            return;
        }

        if (command === "history") {
            this.commandHistory.forEach((cmd, i) => {
                this._appendLine(`  ${i + 1}  ${cmd}`, "stdout");
            });
            this.isExecuting = false;
            return;
        }

        // Показываем спиннер
        const spinnerLine = document.createElement("div");
        spinnerLine.className = "terminal-line terminal-line-info";
        spinnerLine.innerHTML = '<span class="terminal-spinner">⠋</span> Executing...';
        this.outputEl.appendChild(spinnerLine);
        this._scrollToBottom();

        // Анимация спиннера
        const spinChars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"];
        let spinIdx = 0;
        const spinInterval = setInterval(() => {
            spinIdx = (spinIdx + 1) % spinChars.length;
            const spinEl = spinnerLine.querySelector(".terminal-spinner");
            if (spinEl) spinEl.textContent = spinChars[spinIdx];
        }, 80);

        try {
            const resp = await api.fetchApi("/terminal/execute", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    command: command,
                    session_id: this.sessionId,
                    timeout: 30,
                }),
            });

            clearInterval(spinInterval);
            spinnerLine.remove();

            if (resp.ok) {
                const data = await resp.json();

                if (data.stdout && data.stdout.trim()) {
                    data.stdout.trim().split("\n").forEach(line => {
                        this._appendLine(line, "stdout");
                    });
                }

                if (data.stderr && data.stderr.trim()) {
                    data.stderr.trim().split("\n").forEach(line => {
                        this._appendLine(line, "stderr");
                    });
                }

                if (data.return_code !== 0 && !data.stdout && !data.stderr) {
                    this._appendLine(`Process exited with code ${data.return_code}`, "error");
                }

                // Обновляем рабочую директорию
                if (data.working_dir) {
                    this.currentDir = data.working_dir;
                    this._updateCwd();
                }
            } else {
                const errData = await resp.json().catch(() => ({}));
                this._appendLine(`API Error: ${errData.error || resp.statusText}`, "error");
            }
        } catch (e) {
            clearInterval(spinInterval);
            spinnerLine.remove();
            this._appendLine(`Connection error: ${e.message}`, "error");
        }

        this.isExecuting = false;
        this.inputEl.focus();
    }
}

// ============================================================
// Регистрация расширения в ComfyUI
// ============================================================

app.registerExtension({
    name: "comfyui.terminal.node",

    async setup() {
        injectCSS();
        console.log("[Terminal Node] 🖥️ Extension loaded");
    },

    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        // Добавляем виджет терминала к ноде TerminalInteractive
        if (nodeData.name === "TerminalInteractive") {
            const origOnNodeCreated = nodeType.prototype.onNodeCreated;

            nodeType.prototype.onNodeCreated = function () {
                if (origOnNodeCreated) {
                    origOnNodeCreated.apply(this, arguments);
                }

                const sessionWidget = this.widgets?.find(w => w.name === "session_id");
                const sessionId = sessionWidget?.value || "interactive";

                const terminal = new TerminalWidget(this, sessionId);

                // Добавляем DOM-виджет
                const widget = this.addDOMWidget("terminal_display", "customwidget", terminal.element, {
                    serialize: false,
                    hideOnZoom: false,
                });

                widget.computeSize = function () {
                    return [400, 350];
                };

                // Увеличиваем размер ноды
                this.setSize([450, 550]);

                // Сохраняем ссылку на терминал
                this._terminal = terminal;

                // Обновляем сессию при изменении виджета
                if (sessionWidget) {
                    const origCallback = sessionWidget.callback;
                    sessionWidget.callback = (value) => {
                        if (origCallback) origCallback(value);
                        terminal.sessionId = value;
                        terminal._loadSessionInfo();
                    };
                }
            };

            // Обработка результатов выполнения ноды
            const origOnExecuted = nodeType.prototype.onExecuted;
            nodeType.prototype.onExecuted = function (output) {
                if (origOnExecuted) {
                    origOnExecuted.apply(this, arguments);
                }

                if (this._terminal && output) {
                    if (output.text?.[0]) {
                        this._terminal._appendLine(output.text[0], "stdout");
                    }
                    if (output.working_dir?.[0]) {
                        this._terminal.currentDir = output.working_dir[0];
                        this._terminal._updateCwd();
                    }
                }
            };
        }

        // Добавляем превью вывода к ноде TerminalExecute
        if (nodeData.name === "TerminalExecute") {
            const origOnExecuted = nodeType.prototype.onExecuted;
            nodeType.prototype.onExecuted = function (output) {
                if (origOnExecuted) {
                    origOnExecuted.apply(this, arguments);
                }

                // Показываем результат в заголовке ноды
                if (output?.full_output) {
                    const text = Array.isArray(output.full_output) 
                        ? output.full_output[0] 
                        : output.full_output;
                    if (text) {
                        this.title = `🖥️ Terminal Execute [${text.includes("[Exit code: 0]") ? "✅" : "❌"}]`;
                    }
                }
            };
        }

        // Добавляем превью к TerminalBatch
        if (nodeData.name === "TerminalBatch") {
            const origOnExecuted = nodeType.prototype.onExecuted;
            nodeType.prototype.onExecuted = function (output) {
                if (origOnExecuted) {
                    origOnExecuted.apply(this, arguments);
                }

                if (output?.total_errors !== undefined) {
                    const errors = Array.isArray(output.total_errors) 
                        ? output.total_errors[0] 
                        : output.total_errors;
                    this.title = `🖥️ Terminal Batch [${errors === 0 ? "✅ All OK" : `❌ ${errors} errors`}]`;
                }
            };
        }
    },
});
