<div align="center">

**English** · [Русский](https://github.com/badlinuxuser/tgmedia/blob/main/README.ru.md)

# tgmedia

**Beautiful TUI / CLI downloader of media from Telegram channels**
video · photos · music — range selection, progress bars, Windows and Linux

[![PyPI](https://img.shields.io/pypi/v1.0.0/tgmedia?style=for-the-badge&logo=pypi&logoColor=white&color=3775A9)](https://pypi.org/project/tgmedia/)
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

---

## Features

- **Step-by-step TUI**: folder → channel link → media type → account login → scan → selection → download.
- **CLI mode** for scripts and automation: every option can be passed as an argument.
- **Three media types**: video, photos, music.
- **Numbering from oldest to newest** and a link to each message; the list of links can be saved to a file.
- **Flexible selection**: any `FROM-TO` range (e.g. `10-50`), multiple ranges and numbers separated by commas, open ranges (`200-`, `-30`) and `all`. The interactive hints adapt to the number of files found.
- **Beautiful progress**: overall and per-file, speed, remaining time, colored output.
- **Reliable downloads**: concurrency (`-j`), retries, FloodWait handling, skipping already downloaded files, `*.part` for incomplete downloads.
- **Settings in one place**: the `tgmedia config` command (menu or `set/get/unset`) — `api_id`, `api_hash`, phone, session file path, whether to delete the session after use, download folder, thread count, proxy and more.
- **Windows and Linux**, the same `tgmedia` command on both.

## Installation

```bash
pipx install tgmedia            # recommended (isolated environment)
pipx install "tgmedia[proxy]"   # same + proxy support
# or
python -m pip install --user tgmedia
python -m pip install cryptg    # optional: speeds up downloads
```

| Method | Command |
|---|---|
| PyPI | `pipx install tgmedia` |
| Arch Linux (AUR) | `yay -S tgmedia` |
| npm (launcher, requires Python) | `npm install -g tgmedia` |
| From source | `git clone https://github.com/badlinuxuser/tgmedia && cd tgmedia && poetry install` (or `pip install .`) |

More details: [docs/installation.md](https://github.com/badlinuxuser/tgmedia/blob/main/docs/installation.md).

> You need an `api_id` and `api_hash` from <https://my.telegram.org/apps>. The tool asks for them on first run and stores them locally.
> Everything can be configured in advance with `tgmedia config` (see [Configuration](https://github.com/badlinuxuser/tgmedia/blob/main/docs/configuration.md)).

## Quick start

```bash
tgmedia                                   # interactive mode
```

```bash
# CLI mode
tgmedia -c https://t.me/channel -t video -o ./videos -s 10-50,120-180 -j 4 -y

# only list links (nothing is downloaded)
tgmedia -c @channel -t music -o ./music --list-only

# forget the saved session
tgmedia --logout
```

### Configuration

```bash
tgmedia config                          # interactive menu
tgmedia config set api_id 123456        # or with a single command
tgmedia config set delete_session on    # delete the session file after use
tgmedia config show
```

<img src="https://raw.githubusercontent.com/badlinuxuser/tgmedia/main/docs/assets/config.svg" alt="tgmedia config" width="820">

Priority: flags > environment variables > `config.json` > defaults.
Details and the full list of options: [docs/configuration.md](https://github.com/badlinuxuser/tgmedia/blob/main/docs/configuration.md).

### Selection syntax

| Input | What gets downloaded |
|---|---|
| `FROM-TO` | any range, both bounds inclusive (e.g. `10-50`) |
| `10-50, 120-180, 7` | any combination of ranges and numbers separated by commas |
| `FROM-` | from the given number up to the newest (e.g. `200-`) |
| `-TO` | from the first up to the given number (e.g. `-30` — the 30 oldest) |
| `all` | everything found |

While choosing, the commands `list` (full table with links), `links` (save links to a file) and `q` (quit) are available.

## Development

The build backend is [Poetry](https://python-poetry.org/) (`poetry-core`).

```bash
git clone https://github.com/badlinuxuser/tgmedia && cd tgmedia
poetry install                 # environment + dependencies
poetry run tgmedia --help      # run from source
poetry build                   # dist/*.whl and dist/*.tar.gz
```

## Documentation

| Section | What it covers |
|---|---|
| [Installation](https://github.com/badlinuxuser/tgmedia/blob/main/docs/installation.md) | pip, pipx, AUR, npm, Windows, `api_id` |
| [Usage](https://github.com/badlinuxuser/tgmedia/blob/main/docs/usage.md) | step-by-step walkthrough of interactive mode |
| [Configuration](https://github.com/badlinuxuser/tgmedia/blob/main/docs/configuration.md) | `tgmedia config`: all options, session, proxy, priorities |
| [CLI reference](https://github.com/badlinuxuser/tgmedia/blob/main/docs/cli-reference.md) | all options, exit codes, examples |
| [Selection syntax](https://github.com/badlinuxuser/tgmedia/blob/main/docs/selection-syntax.md) | ranges and errors |
| [How it works](https://github.com/badlinuxuser/tgmedia/blob/main/docs/how-it-works.md) | scanning, file names, retries |
| [Troubleshooting & FAQ](https://github.com/badlinuxuser/tgmedia/blob/main/docs/troubleshooting.md) | FloodWait, private channels, speed |

## Responsible use

The tool works on behalf of your account through the official Telegram API (Telethon). Download only content
you have the rights to, and respect the [Telegram Terms of Service](https://telegram.org/tos) and copyright law.
Do not set `-j` too high: Telegram may temporarily restrict your account (FloodWait).
`*.session` files grant full access to your account — never share them or commit them to git.

## License

[MIT](https://github.com/badlinuxuser/tgmedia/blob/main/LICENSE) © 2026 badlinuxuser
