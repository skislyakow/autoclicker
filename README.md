# autoclicker

[![tests](https://github.com/skislyakow/autoclicker/actions/workflows/tests.yml/badge.svg)](https://github.com/skislyakow/autoclicker/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue?logo=python&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
![GitHub last commit](https://img.shields.io/github/last-commit/skislyakow/autoclicker)
![GitHub repo size](https://img.shields.io/github/repo-size/skislyakow/autoclicker)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

Telegram-управляемый бот для автоматизации действий в браузере через `pyautogui`.
Работает в Docker-контейнере с виртуальным дисплеем (Xvfb) и VNC, поэтому
графический интерфейс можно наблюдать извне.

> ⚠️ **Важно.** Проект предназначен для обучения и автоматизации тестовых
> сценариев. Используйте его только там, где это разрешено правилами сайта и
> законодательством. Автор не несёт ответственности за использование бота.

## Возможности

- Приём команд через Telegram long polling: `/start` для подписки на логи,
  `/status` для состояния, `/stop` для остановки и сообщение вида
  `матч, исход, условие коэффициента, сумма` для постановки задачи.
- Доступ только для администраторов из `TELEGRAM_ADMIN_IDS`.
- Очередь задач (producer/consumer): получение сообщений и обработка ставок
  работают в отдельных потоках.
- Логирование в консоль и всем подписчикам, включая debug-режим.
- Готовый `Dockerfile` и `docker-compose.yml`: Xvfb, fluxbox, Firefox, x11vnc.
- Конфигурация полностью вынесена в переменные окружения (`.env`).

## Структура

```text
.
├── app/
│   ├── main.py              # точка входа: python -m app.main
│   ├── config.py            # конфигурация из окружения
│   ├── telegram_client.py   # polling, отправка логов, подписчики
│   ├── browser.py           # запуск браузера и вход на сайт
│   ├── betting.py           # обработка ставок (пока заглушки)
│   ├── worker.py            # поток-потребитель очереди
│   ├── gui.py               # обёртки над pyautogui
│   ├── ocr.py               # инициализация Mistral-клиента
│   ├── task_store.py        # персистентная очередь задач (SQLite)
│   └── find_coordinate.py   # утилита для поиска координат курсора
├── tests/                   # юнит-тесты (pytest)
├── .github/workflows/       # CI: прогон тестов
├── .env.example             # шаблон переменных окружения
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
├── start.sh
└── LICENSE
```

## Быстрый старт (Docker)

```bash
cp .env.example .env
# Отредактируйте .env: токен бота, данные для входа и TELEGRAM_ADMIN_IDS
docker compose up -d --build
```

Наблюдать за рабочим столом можно через VNC: `localhost:5900`. Порт привязан
только к `127.0.0.1`, а доступ без пароля — это только для локальной отладки.
Список подписчиков сохраняется в `./state/subscribers.txt`, очередь задач — в
`./state/tasks.sqlite3`. Оба файла живут вне контейнера и переживают перезапуск.

Остановка: `docker compose down`.

## Локальный запуск

Требуются Python 3.11+ и системные зависимости (`Xvfb`, `firefox`).

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
python -m app.main
```

### Формат команды

```text
Реал Мадрид - Барселона, 1, >2.0, 1000.50
```

Поля через запятую: название матча, исход (`1`, `x`, `2` или произвольный
вариант), условие коэффициента, сумма (разделитель — точка).

### Настройка координат

По умолчанию все точки привязаны к разрешению `1280x720` (см. `app/layout.py`).
Если разрешение или вёрстка сайта отличаются, задайте `XVFB_SCREEN` и
переопределите нужные поля через `GUI_LAYOUT` — менять код не нужно:

```dotenv
XVFB_SCREEN=1920x1080x24
GUI_LAYOUT={"main_page_pixel":[150,400],"login_field":[600,377],"predefined_outcomes":{"1":[483,570],"x":[543,570],"2":[606,570]}}
```

Доступные поля перечислены в `app/layout.py`. Запустите
`python -m app.find_coordinate`, чтобы узнать координаты курсора.

### Очередь задач

Задачи хранятся в SQLite (`TASKS_DB_PATH`). При старте задачи, оставшиеся в
состоянии `processing` после падения воркера, автоматически возвращаются в
очередь. При ошибке обработки задача тоже возвращается в очередь и будет
повторена. Команда `/status` показывает количество ожидающих задач.

### Утилита координат

```bash
python -m app.find_coordinate
```

`Ctrl+Shift+R` — вывести текущие координаты курсора, `Ctrl+Shift+Q` — выйти.

## Переменные окружения

| Переменная | Назначение | Обязательно |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | Токен бота от @BotFather | да |
| `BOOKMAKER_PHONE` | Телефон для входа на сайт | да |
| `BOOKMAKER_PASSWORD` | Пароль для входа на сайт | да |
| `BROWSER_AUTH_LOGIN` | Логин сессии, вводимый в адресной строке браузера | да |
| `BROWSER_AUTH_PASSWORD` | Пароль сессии | да |
| `MISTRAL_API_KEY` | Ключ Mistral AI (для будущего OCR) | при `OCR_PROVIDER=mistral` |
| `OCR_PROVIDER` | Провайдер OCR, по умолчанию `mistral` | нет |
| `DEBUG_LOGGING` | Отладочные сообщения в логах (`true`/`false`) | нет |
| `SUBSCRIBERS_FILE` | Путь к файлу подписчиков | нет |
| `TASKS_DB_PATH` | Путь к SQLite-базе очереди задач | нет |
| `TELEGRAM_ADMIN_IDS` | chat_id администраторов через запятую | да |
| `XVFB_SCREEN` | разрешение виртуального дисплея, `1280x720x24` по умолчанию | нет |
| `GUI_LAYOUT` | JSON с координатами и цветами (см. ниже) | нет |

## Тесты

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

Тесты не требуют реального браузера, экрана или токенов: GUI-вызовы и сетевые
запросы подменяются заглушками. CI выполняет тот же прогон на Python 3.11/3.12.

## Известные ограничения

- Функции `find_match`, `find_complex_outcome_and_click`, `find_bet_input_coords`
  и `do_bet_placement` в `app/betting.py` остаются заглушками: реальная ставка
  не отправляется. Это состояние унаследовано от предыдущей версии проекта.
- Переопределение координат через `GUI_LAYOUT` пока не проверено на боевом сайте: настройте разрешение и точки под свою вёрстку.
- OCR на базе Mistral пока только инициализируется, распознавание не реализовано.
- Очередь гарантирует хотя бы одну доставку: если воркер упал после начала, но
  до удаления задачи, она будет повторена (возможны дубли ставок).
- `/stop` останавливает только циклы бота в контейнере; пока нет удалённой
  перезапускающей команды — используйте `docker compose restart`.

## Безопасность

Ранее в публичной истории репозитория (`app/bot.py` до рефакторинга) содержались
реальные учётные данные и сессионные строки. История была переписана через
`git filter-repo` с force-push, но **это не заменяет ротацию**: секреты могли
попасть в форки, кэши и логи.

### Чек-лист ротации

1. Сменить пароль аккаунта на сайте и подтвердить смену по email/SMS.
2. Завершить все активные сессии в настройках аккаунта (если такая функция есть).
3. Отозвать старый и получить новый токен через `@BotFather` (`/revoke`, затем
   `/token`) — старый токен считайте скомпрометированным.
4. Заполнить новые значения в локальном `.env` и перезапустить контейнер.
5. Проверить, что старые значения не остались в других репозиториях, заметках
   и конфигурациях; если есть форки, попросить их владельцев обновиться.
6. Включить secret scanning в настройках репозитория как дополнительную защиту.

## Лицензия

[MIT](LICENSE)
