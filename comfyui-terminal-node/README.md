# 🖥️ ComfyUI Terminal Node

**Полноценный терминал прямо в интерфейсе ComfyUI** — выполняйте команды, управляйте файлами и работайте с окружением, не покидая рабочее пространство.

![Terminal Node Preview](https://img.shields.io/badge/ComfyUI-Terminal_Node-64ffda?style=for-the-badge&logo=terminal&logoColor=white)
![Version](https://img.shields.io/badge/version-1.0.0-blue?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

---

## ✨ Возможности

- 🖥️ **Интерактивный терминал** — полноценный терминал с вводом команд прямо в ноде
- 📦 **Пакетное выполнение** — запуск нескольких команд последовательно
- 📜 **История команд** — навигация по истории стрелками ↑↓
- 🔄 **Сессии** — рабочая директория и окружение сохраняются между вызовами
- 📁 **Файловые операции** — быстрый просмотр, чтение и запись файлов
- 🌍 **Переменные окружения** — управление ENV-переменными сессии
- 🎨 **Красивый UI** — тёмная тема в стиле настоящего терминала
- ⌨️ **Автодополнение** — Tab для автодополнения путей
- 📋 **Копирование** — быстрое копирование вывода в буфер обмена

---

## 📦 Установка

### Способ 1: ComfyUI Manager (рекомендуется)

1. Откройте **ComfyUI Manager**
2. Нажмите **Install Custom Nodes**
3. Найдите `Terminal Node`
4. Нажмите **Install**
5. Перезапустите ComfyUI

### Способ 2: Git Clone

```bash
cd ComfyUI/custom_nodes/
git clone https://github.com/your-username/comfyui-terminal-node.git
```

Перезапустите ComfyUI.

### Способ 3: Ручная установка

1. Скачайте архив с релизами
2. Распакуйте в `ComfyUI/custom_nodes/comfyui-terminal-node/`
3. Перезапустите ComfyUI

---

## 🎯 Ноды

### 🖥️ Terminal Execute

Выполняет одну команду в терминале.

| Вход | Тип | Описание |
|------|-----|----------|
| `command` | STRING | Команда для выполнения |
| `session_id` | STRING | ID сессии (по умолчанию: "default") |
| `working_directory` | STRING | Рабочая директория |
| `timeout` | INT | Таймаут в секундах (1-300) |
| `trigger` | * | Триггер для запуска |

| Выход | Тип | Описание |
|-------|-----|----------|
| `stdout` | STRING | Стандартный вывод |
| `stderr` | STRING | Вывод ошибок |
| `return_code` | INT | Код возврата |
| `full_output` | STRING | Полный вывод в стиле терминала |

---

### 🖥️ Terminal Batch

Выполняет несколько команд последовательно (каждая строка — отдельная команда).

| Вход | Тип | Описание |
|------|-----|----------|
| `commands` | STRING | Команды (по одной на строку) |
| `stop_on_error` | BOOLEAN | Остановиться при ошибке |

| Выход | Тип | Описание |
|-------|-----|----------|
| `full_output` | STRING | Полный вывод всех команд |
| `errors` | STRING | Только ошибки |
| `total_errors` | INT | Количество ошибок |

---

### 🖥️ Terminal Interactive

Интерактивный терминал с полноценным UI-виджетом.

**Особенности:**
- Встроенный виджет терминала прямо в ноде
- История команд (↑↓)
- Автодополнение (Tab)
- Цветной вывод
- Статус-бар с текущей директорией

---

### 📜 Terminal History

Просмотр истории команд сессии.

---

### 🌍 Terminal Environment

Управление переменными окружения:
- `get` — получить значение переменной
- `set` — установить переменную
- `list` — список всех переменных
- `delete` — удалить переменную

---

### 📁 Terminal File Ops

Быстрые файловые операции:
- `list_dir` — содержимое директории
- `read_file` — чтение файла
- `write_file` — запись в файл
- `file_info` — информация о файле
- `find_files` — поиск файлов по паттерну

---

## ⌨️ Горячие клавиши (в интерактивном терминале)

| Клавиша | Действие |
|---------|----------|
| `Enter` | Выполнить команду |
| `↑` / `↓` | Навигация по истории |
| `Tab` | Автодополнение |
| `Ctrl+L` | Очистить терминал |
| `Ctrl+C` | Прервать выполнение |

---

## 🔌 API Эндпоинты

Плагин добавляет REST API для программного доступа:

| Метод | URL | Описание |
|-------|-----|----------|
| POST | `/terminal/execute` | Выполнить команду |
| GET | `/terminal/history/{session_id}` | История сессии |
| GET | `/terminal/sessions` | Список сессий |
| POST | `/terminal/clear/{session_id}` | Очистить историю |
| DELETE | `/terminal/session/{session_id}` | Удалить сессию |
| POST | `/terminal/cwd` | Сменить директорию |
| POST | `/terminal/autocomplete` | Автодополнение |

---

## 📁 Структура проекта

```
comfyui-terminal-node/
├── __init__.py           # Регистрация нод в ComfyUI
├── terminal_node.py      # Серверная логика (Python-ноды)
├── terminal_api.py       # REST API эндпоинты
├── pyproject.toml        # Метаданные проекта
├── README.md             # Документация
└── js/
    └── terminal_widget.js  # Фронтенд-виджет терминала
```

---

## ⚠️ Безопасность

> **Внимание:** Этот плагин выполняет произвольные команды на вашей системе. Используйте его только в доверенном окружении. Не открывайте ComfyUI с этим плагином в публичный интернет без дополнительной защиты.

---

## 🛠️ Примеры использования

### Установка Python-пакета
```
pip install transformers
```

### Проверка GPU
```
nvidia-smi
```

### Просмотр моделей
```
ls -la ComfyUI/models/checkpoints/
```

### Скачивание модели
```
wget https://example.com/model.safetensors -O ComfyUI/models/checkpoints/model.safetensors
```

### Пакетные команды (Terminal Batch)
```
echo "Starting setup..."
pip install -r requirements.txt
python setup.py
echo "Done!"
```

---

## 📄 Лицензия

MIT License — используйте свободно.

---

## 🤝 Вклад

Pull requests приветствуются! Для крупных изменений сначала откройте issue.

---

**Сделано с ❤️ для сообщества ComfyUI**
