# Установка

Требуется **Python 3.9 или новее**. Поддерживаются Windows и Linux.

## 1. pipx (рекомендуется)

`pipx` ставит утилиту в изолированное окружение и добавляет команду `tgmedia` в `PATH`.

```bash
# Linux (пример для Debian/Ubuntu)
sudo apt install pipx && pipx ensurepath

# Windows (PowerShell)
py -m pip install --user pipx
py -m pipx ensurepath

pipx install tgmedia
```

Обновление: `pipx upgrade tgmedia`. Удаление: `pipx uninstall tgmedia`.

## 2. pip

```bash
python -m pip install --user tgmedia
```

На Windows используйте `py -m pip install --user tgmedia`. Если команда `tgmedia` не находится, добавьте каталог
скриптов Python в `PATH` либо запускайте `python -m tgmedia`.

## 3. Arch Linux (AUR)

```bash
yay -S tgmedia        # или paru -S tgmedia
```

## 4. npm (лаунчер)

Пакет на npm - тонкая обёртка: сама программа написана на Python, поэтому нужен **Python 3.9+** (и интернет при
первом запуске).

```bash
npm install -g tgmedia
tgmedia --version
```

Как работает лаунчер:

1. если задана переменная `TGMEDIA_PYTHON` - использует этот интерпретатор (в нём должен быть установлен `tgmedia`);
2. иначе, если в найденном на `PATH` Python 3.9+ уже есть пакет `tgmedia` (например, после `pip install --user tgmedia`) -
   использует его;
3. иначе при первом запуске создаёт приватное окружение (`~/.cache/tgmedia-npm` на Linux,
   `%LOCALAPPDATA%\tgmedia-npm` на Windows) и ставит туда `tgmedia` той же версии, что и npm-пакет (около 10 секунд).
   Дальше запуск мгновенный.

На Debian/Ubuntu для шага 3 нужен модуль venv: `sudo apt install python3-venv`. Если вы ставили `tgmedia` через
`pipx`, npm-лаунчер не нужен - команда `tgmedia` уже доступна.

## 5. Из исходников

```bash
git clone https://github.com/badlinuxuser/tgmedia
cd tgmedia
poetry install
poetry run tgmedia --help
```

Без Poetry:

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e .
```

Или без установки: `pip install -r requirements.txt && python tgmedia.py`.

## Прокси (необязательно)

```bash
pipx install "tgmedia[proxy]"      # или: pip install "tgmedia[proxy]"
tgmedia config set proxy socks5://127.0.0.1:1080
```

## Ускорение (необязательно)

```bash
pip install cryptg
```

`cryptg` - быстрая реализация шифрования для Telethon; заметно ускоряет скачивание больших файлов.
В AUR соответствующий пакет - `python-cryptg` (опциональная зависимость).

## Получение api_id и api_hash

1. Откройте <https://my.telegram.org/apps> и войдите своим номером.
2. Создайте приложение (название и короткое имя - любые).
3. Скопируйте **api_id** и **api_hash**.

При первом запуске `tgmedia` спросит их и сохранит в конфиг (права `600` на Linux). Заранее их можно задать командой
`tgmedia config` (меню) или `tgmedia config set api_id …` / `tgmedia config set api_hash …`.
Другие способы:

```bash
export TG_API_ID=123456
export TG_API_HASH=0123456789abcdef0123456789abcdef
# или аргументами: tgmedia --api-id 123456 --api-hash 0123...
```

Приоритет: аргументы → переменные окружения → `config.json` → значения по умолчанию.
Все остальные параметры (телефон, путь к сессии, удаление сессии, прокси, …) - в [configuration.md](configuration.md).

## Проверка

```bash
tgmedia --version
tgmedia --help
```
