# tgmedia (npm launcher)

A thin launcher for **tgmedia** - a TUI/CLI downloader of video, photos and music from Telegram channels.
The program itself is written in Python; this package makes it available through npm.

```bash
npm install -g tgmedia
tgmedia --help
```

**Requirements:** Python 3.9+ and an internet connection on the first run.

On the first run the launcher creates a private virtual environment in your cache folder
(`~/.cache/tgmedia-npm` or `%LOCALAPPDATA%\tgmedia-npm`) and installs the matching `tgmedia` version from PyPI
into it (about 10 seconds, once per version). If a Python on your `PATH` already has `tgmedia`
(`pip install tgmedia`), that one is used instead.

On Debian/Ubuntu you may need `sudo apt install python3-venv`.

| Variable | Meaning |
|---|---|
| `TGMEDIA_PYTHON` | use this interpreter (it must have `tgmedia` installed) |
| `TGMEDIA_PIP_SPEC` | requirement to install instead of `tgmedia[proxy]==<version>` |
| `TGMEDIA_NPM_HOME` | where the private environment is created |

Full documentation: https://github.com/badlinuxuser/tgmedia

License: MIT
