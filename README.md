<div align="center">

# tgmedia

**Красивый TUI / CLI загрузчик медиа из Telegram-каналов**
видео · фото · музыка — выбор диапазонов, прогресс-бары, Windows и Linux

[![PyPI](https://img.shields.io/pypi/v/tgmedia?style=for-the-badge&logo=pypi&logoColor=white&color=3775A9)](https://pypi.org/project/tgmedia/)
[![Python](https://img.shields.io/pypi/pyversions/tgmedia?style=for-the-badge&logo=python&logoColor=white)](https://pypi.org/project/tgmedia/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](https://github.com/badlinuxuser/tgmedia/blob/main/LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-0ea5e9?style=for-the-badge&logo=gnometerminal&logoColor=white)](https://github.com/badlinuxuser/tgmedia/blob/main/docs/installation.md)

[![AUR](https://img.shields.io/aur/version/tgmedia?style=flat-square&logo=archlinux&logoColor=white&color=1793D1&label=AUR)](https://aur.archlinux.org/packages/tgmedia)
[![npm](https://img.shields.io/npm/v/tgmedia?style=flat-square&logo=npm&logoColor=white&color=CB3837&label=npm%20launcher)](https://www.npmjs.com/package/tgmedia)
[![Downloads](https://img.shields.io/pypi/dm/tgmedia?style=flat-square&logo=pypi&logoColor=white&label=downloads)](https://pypi.org/project/tgmedia/)
[![Built with Telethon](https://img.shields.io/badge/built%20with-Telethon-26A5E4?style=flat-square&logo=telegram&logoColor=white)](https://github.com/LonamiWebs/Telethon)
[![TUI by Rich](https://img.shields.io/badge/TUI-Rich-9d4edd?style=flat-square)](https://github.com/Textualize/rich)
[![Stars](https://img.shields.io/github/stars/badlinuxuser/tgmedia?style=flat-square&logo=github&color=f59e0b)](https://github.com/badlinuxuser/tgmedia/stargazers)
[![Issues](https://img.shields.io/github/issues/badlinuxuser/tgmedia?style=flat-square&logo=github)](https://github.com/badlinuxuser/tgmedia/issues)

<img src="https://raw.githubusercontent.com/badlinuxuser/tgmedia/main/docs/assets/preview.svg" alt="tgmedia preview" width="820">

</div>

[English](README.en.md) | Русский

---

## Возможности

- **Пошаговый TUI**: папка → ссылка на канал → тип медиа → вход в аккаунт → сканирование → выбор → загрузка.
- **CLI-режим** для скриптов и автоматизации: все параметры можно передать аргументами.
- **Три типа медиа**: видео, фото, музыка.
- **Нумерация от старого к новому** и ссылка на каждое сообщение; список ссылок можно сохранить в файл.
- **Гибкий выбор**: любой промежуток `FROM-TO` (например `10-50`), несколько промежутков и номеров через запятую, открытые диапазоны (`200-`, `-30`) и `all`. Подсказки в интерфейсе подстраиваются под число найденных файлов.
- **Красивый прогресс**: общий и пофайловый, скорость, оставшееся время, цветной вывод.
- **Надёжная загрузка**: параллельность (`-j`), повторы, обработка FloodWait, пропуск уже скачанного, `*.part` для недокачанного.
- **Настройки в одном месте**: команда `tgmedia config` (меню или `set/get/unset`) - `api_id`, `api_hash`, телефон, путь к файлу сессии, удалять ли сессию после работы, папка загрузки, число потоков, прокси и другое.
- **Windows и Linux**, одна и та же команда `tgmedia`.

## Установка

```bash
pipx install tgmedia            # рекомендуется (изолированное окружение)
pipx install "tgmedia[proxy]"   # то же + поддержка прокси
# или
python -m pip install --user tgmedia
python -m pip install cryptg    # необязательно: ускоряет загрузку
```

| Способ | Команда |
|---|---|
| PyPI | `pipx install tgmedia` |
| Arch Linux (AUR) | `yay -S tgmedia` |
| npm (лаунчер, нужен Python) | `npm install -g tgmedia` |
| Из исходников | `git clone https://github.com/badlinuxuser/tgmedia && cd tgmedia && poetry install` (или `pip install .`) |

Подробнее: [docs/installation.md](https://github.com/badlinuxuser/tgmedia/blob/main/docs/installation.md).

> Для работы нужны `api_id` и `api_hash` с <https://my.telegram.org/apps>. Утилита спросит их при первом запуске и сохранит локально.
> Всё можно настроить заранее: `tgmedia config` (см. [Настройки](https://github.com/badlinuxuser/tgmedia/blob/main/docs/configuration.md)).

## Быстрый старт

```bash
tgmedia                                   # интерактивный режим
```

```bash
# CLI-режим
tgmedia -c https://t.me/channel -t video -o ./videos -s 10-50,120-180 -j 4 -y

# только список со ссылками (ничего не скачивается)
tgmedia -c @channel -t music -o ./music --list-only

# забыть сохранённую сессию
tgmedia --logout
```

### Настройки

```bash
tgmedia config                          # интерактивное меню
tgmedia config set api_id 123456        # или одной командой
tgmedia config set delete_session on    # удалять файл сессии после работы
tgmedia config show
```

<img src="https://raw.githubusercontent.com/badlinuxuser/tgmedia/main/docs/assets/config.svg" alt="tgmedia config" width="820">

Приоритет: флаги > переменные окружения > `config.json` > значения по умолчанию.
Подробности и список параметров: [docs/configuration.md](https://github.com/badlinuxuser/tgmedia/blob/main/docs/configuration.md).

### Синтаксис выбора

| Ввод | Что скачается |
|---|---|
| `FROM-TO` | любой промежуток, обе границы включены (например `10-50`) |
| `10-50, 120-180, 7` | любое сочетание промежутков и номеров через запятую |
| `FROM-` | от номера и до самого нового (например `200-`) |
| `-TO` | с первого по указанный (например `-30` - 30 самых старых) |
| `all` | всё найденное |

Во время выбора доступны команды `list` (вся таблица со ссылками), `links` (сохранить ссылки в файл) и `q` (выход).

## Разработка

Сборочное ядро - [Poetry](https://python-poetry.org/) (`poetry-core`).

```bash
git clone https://github.com/badlinuxuser/tgmedia && cd tgmedia
poetry install                 # окружение + зависимости
poetry run tgmedia --help      # запуск из исходников
poetry build                   # dist/*.whl и dist/*.tar.gz
```

## Документация

| Раздел | О чём |
|---|---|
| [Установка](https://github.com/badlinuxuser/tgmedia/blob/main/docs/installation.md) | pip, pipx, AUR, npm, Windows, `api_id` |
| [Использование](https://github.com/badlinuxuser/tgmedia/blob/main/docs/usage.md) | пошагово по интерактивному режиму |
| [Настройки](https://github.com/badlinuxuser/tgmedia/blob/main/docs/configuration.md) | `tgmedia config`: все параметры, сессия, прокси, приоритеты |
| [CLI-справочник](https://github.com/badlinuxuser/tgmedia/blob/main/docs/cli-reference.md) | все опции, коды возврата, примеры |
| [Синтаксис выбора](https://github.com/badlinuxuser/tgmedia/blob/main/docs/selection-syntax.md) | диапазоны и ошибки |
| [Как это работает](https://github.com/badlinuxuser/tgmedia/blob/main/docs/how-it-works.md) | сканирование, имена файлов, повторы |
| [Проблемы и FAQ](https://github.com/badlinuxuser/tgmedia/blob/main/docs/troubleshooting.md) | FloodWait, закрытые каналы, скорость |
| [Публикация](https://github.com/badlinuxuser/tgmedia/blob/main/docs/publishing.md) | релиз на PyPI, npm и AUR |

## Ответственное использование

Утилита работает от имени вашего аккаунта через официальный API Telegram (Telethon). Скачивайте только тот контент,
на который у вас есть права, соблюдайте [условия использования Telegram](https://telegram.org/tos) и авторское право.
Не ставьте слишком большое значение `-j`: Telegram может временно ограничить аккаунт (FloodWait).
Файлы `*.session` дают полный доступ к аккаунту — никому их не передавайте и не коммитьте в git.

## Лицензия

[MIT](https://github.com/badlinuxuser/tgmedia/blob/main/LICENSE) © 2026 badlinuxuser
