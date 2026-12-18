# Настройки: `tgmedia config`

Все параметры утилиты хранятся в одном файле `config.json`. Его можно менять тремя способами:

```bash
tgmedia config                       # интерактивное меню
tgmedia config set api_id 123456     # одной командой (для скриптов)
tgmedia config show                  # посмотреть всё
```

Изменения сохраняются сразу. Интерфейс команды - на английском, как и у всей утилиты.

## Где лежит файл

```bash
tgmedia config path
```

| ОС | Путь |
|---|---|
| Linux | `~/.config/tgmedia/config.json` (учитывается `XDG_CONFIG_HOME`) |
| Windows | `%APPDATA%\tgmedia\config.json` |
| любая | `$TGMEDIA_CONFIG_DIR/config.json`, если задана эта переменная |

Файл создаётся с правами `600` (на Linux): в нём лежат `api_hash` и телефон. Повреждённый файл не ломает запуск:
он переименовывается в `config.json.bak`, а утилита стартует с настройками по умолчанию. Неверное значение
в файле игнорируется с предупреждением, неизвестные ключи сохраняются как есть.

## Приоритет

```
флаги командной строки  >  переменные окружения  >  config.json  >  значения по умолчанию
```

Например, `--phone` перекрывает `TG_PHONE`, а он - `phone` из конфига.

## Параметры

| Параметр | По умолчанию | Описание | Флаг / переменная |
|---|---|---|---|
| `api_id` | - | `api_id` с [my.telegram.org/apps](https://my.telegram.org/apps) | `--api-id`, `TG_API_ID` |
| `api_hash` | - | `api_hash` (32 hex-символа) | `--api-hash`, `TG_API_HASH` |
| `phone` | - | номер для входа (`+14155550123`); с ним вопрос про телефон пропускается | `--phone`, `TG_PHONE` |
| `session` | `session` | файл сессии: просто имя (хранится в папке конфига) или путь | `--session`, `TGMEDIA_SESSION` |
| `delete_session` | `off` | удалять файл сессии после завершения работы | `--delete-session` / `--no-delete-session` |
| `revoke_session` | `off` | вместе с `delete_session`: завершать сессию и на стороне Telegram | - |
| `download_dir` | - | папка загрузки, предлагаемая по умолчанию | - |
| `default_type` | `ask` | `ask`, `video`, `photo` или `music` - тип, предлагаемый по умолчанию | - |
| `jobs` | `3` | параллельных загрузок (1-16) | `-j`, `--jobs` |
| `retries` | `3` | попыток на файл (1-10) | - |
| `skip_existing` | `on` | пропускать уже скачанные файлы | - |
| `confirm` | `on` | спрашивать «Start download?» перед загрузкой | `-y` отключает вопрос на один запуск |
| `banner` | `on` | показывать логотип при запуске | - |
| `proxy` | - | прокси: `socks5://host:port`, `socks4://…`, `http://[user:pass@]host:port` | `--proxy`, `TGMEDIA_PROXY` |

Булевы значения принимают `on/off`, `true/false`, `yes/no`, `1/0`.

## Подкоманды

| Команда | Что делает |
|---|---|
| `tgmedia config` | интерактивное меню (нужен терминал) |
| `tgmedia config show [--reveal]` | таблица всех параметров; `api_hash` и пароль прокси скрыты, `--reveal` показывает полностью |
| `tgmedia config get KEY` | печатает одно значение (удобно в скриптах) |
| `tgmedia config set KEY VALUE` | задаёт значение; также `KEY=VALUE`. Имена можно писать через дефис: `api-id` |
| `tgmedia config unset KEY` | возвращает параметр к значению по умолчанию |
| `tgmedia config path` | печатает путь к файлу |
| `tgmedia config reset [-y]` | удаляет файл конфига (сессии не затрагиваются) |

Ввод проверяется: `api_hash` должен быть из 32 hex-символов, `jobs` - от 1 до 16 и т. д. При ошибке команда печатает
причину и завершается с кодом `2`, а файл не меняется.

### Интерактивное меню

В меню видна таблица с номерами. Введите номер или имя параметра, чтобы изменить его, `-номер` (например `-9`) -
чтобы вернуть к значению по умолчанию, `q` - чтобы выйти. Пустой ввод при редактировании оставляет значение как есть.

## Сессия: где хранить и удалять ли

`session` задаёт, где лежит файл входа в аккаунт:

```bash
tgmedia config set session work                # ~/.config/tgmedia/work.session
tgmedia config set session ~/.tg/personal      # любой путь; папки создаются сами
tgmedia --session work -c @chan -t video ...   # на один запуск
```

Суффикс `.session` дописывать не нужно (если указан - отбрасывается). Смена пути **не переносит** существующую сессию:
скопируйте файл вручную или войдите заново.

### Удаление сессии после работы

```bash
tgmedia config set delete_session on
```

После каждого запуска (в том числе завершившегося ошибкой) файл сессии удаляется локально, и при следующем запуске
понадобится новый вход: код из Telegram (и пароль 2FA). Это полезно на чужом или общем компьютере.

- Само по себе `delete_session` убирает только локальный файл: в Telegram (Настройки → Устройства) сеанс останется
  активным, пока вы не завершите его вручную.
- `revoke_session on` дополнительно завершает сеанс на стороне Telegram - он исчезает из списка устройств.
- Частые новые входы могут привести к временным ограничениям на запрос кода (FloodWait), поэтому для повседневной
  работы на своём компьютере оставьте `delete_session off`.
- На один запуск настройку можно перекрыть: `--delete-session` / `--no-delete-session`.

## Прокси

```bash
pip install "tgmedia[proxy]"                     # или: pipx inject tgmedia "python-socks[asyncio]"
tgmedia config set proxy socks5://127.0.0.1:1080
tgmedia config set proxy http://user:pass@10.0.0.1:3128
tgmedia config unset proxy
```

Без пакета `python-socks` утилита сообщит, как его поставить. Пароль в `config show` скрывается.

## Подсказка при первом запуске

Если `api_id` и `api_hash` не заданы, перед вопросом утилита показывает панель с адресом сайта и напоминанием, что
всё можно настроить заранее командами `tgmedia config`, флагами или переменными окружения. Введённые ключи
сохраняются в конфиг и больше не спрашиваются. Аналогичная подсказка про `tgmedia config set phone …` появляется,
когда номер телефона не сохранён.

## Примеры

```bash
# разовая настройка «под себя»
tgmedia config set api_id 123456
tgmedia config set api_hash 0123456789abcdef0123456789abcdef
tgmedia config set phone +14155550123
tgmedia config set download_dir ~/Videos/telegram
tgmedia config set default_type video
tgmedia config set confirm off

# общий компьютер: не оставлять следов
tgmedia config set delete_session on
tgmedia config set revoke_session on

# два аккаунта
tgmedia --session home -c @chan -t photo -o ./p -s all
tgmedia --session work -c @chan -t photo -o ./p -s all

# использование в скриптах
tgmedia config get jobs
TGMEDIA_CONFIG_DIR=/etc/tgmedia tgmedia -c @chan -t music -o /data -s all -y
```

> Ключ `api_hash` в истории команд оболочки остаётся, если вводить его через `config set`. Чтобы этого избежать,
> используйте интерактивное меню (`tgmedia config`) или переменную окружения.
