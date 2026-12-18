<div align="center">

# tgmedia

**A beautiful TUI / CLI downloader for media from Telegram channels**
video · photos · music — range selection, progress bars, Windows and Linux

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

[English](README.en.md) | [Русский](README.md)

---

## Features

- **Guided TUI**: folder → channel link → media type → sign in → scan → select → download.
- **CLI mode** for scripts and automation: pass all options as command-line arguments.
- **Three media types**: video, photos, and music.
- **Oldest-to-newest numbering** with a link for every message; save the list of links to a file.
- **Flexible selection**: any `FROM-TO` range (for example, `10-50`), multiple ranges and individual numbers separated by commas, open-ended ranges (`200-`, `-30`), and `all`. Prompts adapt to the number of files found.
- **Clear progress display**: overall and per-file progress, speed, time remaining, and colored output.
- **Reliable downloads**: concurrency (`-j`), retries, FloodWait handling, skipping already-downloaded files, and `*.part` files for incomplete downloads.
- **All settings in one place**: `tgmedia config` (interactive menu or `set/get/unset`) manages `api_id`, `api_hash`, phone number, session file path, whether to delete the session after use, download folder, number of workers, proxy, and more.
- **Windows and Linux**, with the same `tgmedia` command.

## Installation

```bash
pipx install tgmedia            # recommended (isolated environment)
pipx install "tgmedia[proxy]"   # same, with proxy support
# or
python -m pip install --user tgmedia
python -m pip install cryptg    # optional: speeds up downloads
```

| Method | Command |
|---|---|
| PyPI | `pipx install tgmedia` |
| Arch Linux (AUR) | `yay -S tgmedia` |
| npm (launcher; Python required) | `npm install -g tgmedia` |
| From source | `git clone https://github.com/badlinuxuser/tgmedia && cd tgmedia && poetry install` (or `pip install .`) |

More details: [docs/installation.md](https://github.com/badlinuxuser/tgmedia/blob/main/docs/installation.md).

> You need an `api_id` and `api_hash` from <https://my.telegram.org/apps>. The utility will ask for them on first launch and save them locally.
> You can also configure everything in advance with `tgmedia config` (see [Configuration](https://github.com/badlinuxuser/tgmedia/blob/main/docs/configuration.md)).

## Quick start

```bash
tgmedia                                   # interactive mode
```

```bash
# CLI mode
tgmedia -c https://t.me/channel -t video -o ./videos -s 10-50,120-180 -j 4 -y

# list links only (does not download anything)
tgmedia -c @channel -t music -o ./music --list-only

# clear the saved session
tgmedia --logout
```

### Configuration

```bash
tgmedia config                          # interactive menu
tgmedia config set api_id 123456        # or set it with one command
tgmedia config set delete_session on    # delete the session file after use
tgmedia config show
```

<img src="https://raw.githubusercontent.com/badlinuxuser/tgmedia/main/docs/assets/config.svg" alt="tgmedia configuration" width="820">

Precedence: command-line flags > environment variables > `config.json` > defaults.
See [Configuration](https://github.com/badlinuxuser/tgmedia/blob/main/docs/configuration.md) for all available options.

### Selection syntax

| Input | What gets downloaded |
|---|---|
| `FROM-TO` | Any range, including both endpoints (for example, `10-50`) |
| `10-50, 120-180, 7` | Any combination of ranges and individual numbers, separated by commas |
| `FROM-` | From the specified number to the newest (for example, `200-`) |
| `-TO` | From the first item to the specified number (for example, `-30` selects the 30 oldest) |
| `all` | Everything found |

While selecting, use `list` to show the full table with links, `links` to save links to a file, or `q` to quit.

## Development

The build backend is [Poetry](https://python-poetry.org/) (`poetry-core`).

```bash
git clone https://github.com/badlinuxuser/tgmedia && cd tgmedia
poetry install                 # environment and dependencies
poetry run tgmedia --help      # run from source
poetry build                   # dist/*.whl and dist/*.tar.gz
```

## Documentation

| Section | Contents |
|---|---|
| [Installation](https://github.com/badlinuxuser/tgmedia/blob/main/docs/installation.md) | pip, pipx, AUR, npm, Windows, `api_id` |
| [Usage](https://github.com/badlinuxuser/tgmedia/blob/main/docs/usage.md) | Interactive mode, step by step |
| [Configuration](https://github.com/badlinuxuser/tgmedia/blob/main/docs/configuration.md) | `tgmedia config`: all settings, sessions, proxies, precedence |
| [CLI reference](https://github.com/badlinuxuser/tgmedia/blob/main/docs/cli-reference.md) | All options, exit codes, and examples |
| [Selection syntax](https://github.com/badlinuxuser/tgmedia/blob/main/docs/selection-syntax.md) | Ranges and errors |
| [How it works](https://github.com/badlinuxuser/tgmedia/blob/main/docs/how-it-works.md) | Scanning, file names, retries |
| [Troubleshooting and FAQ](https://github.com/badlinuxuser/tgmedia/blob/main/docs/troubleshooting.md) | FloodWait, private channels, speed |
| [Publishing](https://github.com/badlinuxuser/tgmedia/blob/main/docs/publishing.md) | Releases on PyPI, npm, and AUR |

## Responsible use

This utility acts on your account through Telegram's official API (Telethon). Download only content you have the right to access, follow [Telegram's Terms of Service](https://telegram.org/tos), and respect copyright.
Avoid setting `-j` too high: Telegram may temporarily limit your account (FloodWait).
`*.session` files grant full access to your account — never share them or commit them to git.

## License

[MIT](https://github.com/badlinuxuser/tgmedia/blob/main/LICENSE) © 2026 badlinuxuser
