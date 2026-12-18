# CLI-справочник

```
tgmedia [-h] [-c CHANNEL] [-t {video,photo,music}] [-o OUTPUT] [-s SELECT]
        [-j JOBS] [--list-only] [-y] [--phone PHONE] [--api-id API_ID]
        [--api-hash API_HASH] [--session SESSION]
        [--delete-session | --no-delete-session] [--proxy PROXY] [--logout] [-V]

tgmedia config [COMMAND]        # настройки, см. configuration.md
```

## Опции

| Опция | Описание |
|---|---|
| `-c, --channel` | Ссылка на канал, `@username`, `t.me/c/ID/…` или ссылка-приглашение |
| `-t, --type` | Тип медиа: `video`, `photo`, `music` |
| `-o, --output` | Папка для загрузки |
| `-s, --select` | Что скачать: любой промежуток `FROM-TO`, номера через запятую, `FROM-`, `-TO` или `all`; например `10-50`, `1-10,40-60,99`, `200-` ([синтаксис](selection-syntax.md)) |
| `-j, --jobs` | Число параллельных загрузок; по умолчанию значение `jobs` из конфига (`3`) |
| `--list-only` | Ничего не скачивать: показать список и сохранить `links_<тип>.txt` |
| `-y, --yes` | Не спрашивать подтверждение перед загрузкой |
| `--phone` | Номер телефона для входа (если сессии ещё нет) |
| `--api-id`, `--api-hash` | Ключи приложения Telegram |
| `--session` | Имя или путь файла сессии, по умолчанию `session` (удобно для нескольких аккаунтов) |
| `--delete-session`, `--no-delete-session` | Удалить файл сессии после работы / не удалять (перекрывает конфиг) |
| `--proxy` | Прокси: `socks5://host:port`, `socks4://…`, `http://[user:pass@]host:port` (нужен extra `proxy`) |
| `--logout` | Удалить сохранённую сессию и выйти |
| `-V, --version` | Показать версию |
| `-h, --help` | Справка |

## Интерактивно или нет

Если переданы **все** параметры: `--channel`, `--type`, `--output` и (`--select` или `--list-only`), утилита работает
без вопросов и без подтверждения. Если хотя бы одного не хватает - недостающее спросят в TUI, а перед загрузкой
будет запрос подтверждения (его отключает `-y`).

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `TG_API_ID` | `api_id` приложения |
| `TG_API_HASH` | `api_hash` приложения |
| `TG_PHONE` | номер телефона для входа |
| `TGMEDIA_SESSION` | имя или путь файла сессии |
| `TGMEDIA_PROXY` | URL прокси |
| `TGMEDIA_CONFIG_DIR` | каталог с `config.json` и сессиями (вместо стандартного) |
| `XDG_CONFIG_HOME` | (Linux) корень каталога конфигурации |
| `APPDATA` | (Windows) корень каталога конфигурации |

Приоритет: флаги > переменные окружения > `config.json` > значения по умолчанию. Остальные настройки (`retries`,
`skip_existing`, `confirm`, `banner`, `download_dir`, `default_type`, …) задаются только в конфиге -
см. [configuration.md](configuration.md).

## Команда `tgmedia config`

```bash
tgmedia config                       # интерактивное меню
tgmedia config show [--reveal]       # все параметры
tgmedia config get KEY
tgmedia config set KEY VALUE         # или KEY=VALUE
tgmedia config unset KEY
tgmedia config path
tgmedia config reset [-y]
```

Коды возврата: `0` - успех, `2` - неизвестный параметр или недопустимое значение. Подробности - в
[configuration.md](configuration.md).

## Коды возврата

| Код | Значение |
|---|---|
| `0` | Успех (или `--list-only`, или выход по `q` / отказ от загрузки) |
| `1` | Часть файлов не скачана, в канале нет такого медиа или другая ошибка |
| `2` | Неверные аргументы: канал не открылся, некорректный `--select` |
| `130` | Прервано пользователем (`Ctrl+C`) |

## Примеры

```bash
# Первые 100 фото
tgmedia -c @channel -t photo -o ./photos -s 1-100 -y

# Всё видео, 5 потоков
tgmedia -c https://t.me/channel -t video -o ./videos -s all -j 5 -y

# Самые новые, начиная с 480-го номера
tgmedia -c @channel -t music -o ./music -s 480- -y

# Приватный канал по ID
tgmedia -c https://t.me/c/1234567890/1 -t video -o ./v -s all

# Только ссылки
tgmedia -c @channel -t video -o ./v --list-only

# Второй аккаунт
tgmedia --session work -c @channel -t photo -o ./p -s all
tgmedia --session work --logout
```

## Скрипты и серверы без экрана

Первый вход требует ввода кода из Telegram, поэтому первый запуск выполните в обычном терминале.
Затем скопируйте файл `session.session` из каталога конфигурации на сервер (в тот же каталог) - дальше
`tgmedia` будет работать без вопросов, например из `cron`:

```cron
0 4 * * 0  tgmedia -c @channel -t video -o /data/videos -s all -y >> /var/log/tgmedia.log 2>&1
```

Уже скачанные файлы пропускаются, так что повторные запуски докачивают только недостающее.
