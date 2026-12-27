# TaskFlow

[![CI](https://github.com/nachname22234111-bit/taskflow/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/nachname22234111-bit/taskflow/actions/workflows/ci.yml)

## О проекте

TaskFlow — учебный сервис для управления проектами и задачами. Серверная часть написана на Python с использованием Flask, данные хранятся в SQLite.

## Возможности

- Создание, просмотр, изменение и удаление задач.
- Создание проектов и просмотр их задач.
- Добавление и просмотр комментариев к задачам.
- Регистрация и проверка пароля при входе (хеширование bcrypt).
- JSON-ответы об ошибках и локальный журнал `app.log`.

В текущей учебной версии вход проверяет учётные данные, но не выдаёт токен и не ограничивает доступ к маршрутам задач.

## Установка

Требуется Python 3.11 и Git. Выполните в терминале:

```bash
git clone https://github.com/nachname22234111-bit/taskflow.git
cd taskflow
git switch main
python -m venv venv
```

Windows (Git Bash или UCRT64):

```bash
source venv/Scripts/activate
python -m pip install -r requirements.txt
```

Linux / macOS:

```bash
source venv/bin/activate
python -m pip install -r requirements.txt
```

В Windows PowerShell можно использовать `venv\Scripts\python.exe` вместо `python` без активации окружения.

## Запуск

Из корневой папки проекта:

```bash
python backend/app.py
```

Для наполнения пустой базы учебными задачами (по желанию, до запуска сервера):

```bash
python backend/seed.py
```

Сервер при обычном запуске доступен по адресу `http://127.0.0.1:5001`. При первом запуске создаётся локальная база `instance/taskflow.db`. Для проверки откройте `http://127.0.0.1:5001/tasks` в браузере или Postman. Ожидается JSON со списком задач. Завершение сервера — Ctrl+C.

## API

- [Справочник маршрутов](docs/API.md)
- [Документация проекта](docs/index.md)

GitHub Pages предназначен для просмотра документации, а не для запуска Flask или базы SQLite.

## CI

[GitHub Actions](https://github.com/nachname22234111-bit/taskflow/actions) автоматически устанавливает зависимости и проверяет синтаксис и стиль Python при push и pull request.

Локальные проверки:

```bash
python -m pip install flake8
python -m compileall backend
python -m flake8 backend --max-line-length=120
```

Журнал, локальные базы и виртуальное окружение не должны попадать в Git.
