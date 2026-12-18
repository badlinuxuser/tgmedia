#!/usr/bin/env python3
"""tgmedia - download media from Telegram channels (Telethon + Rich).

Interactive mode:  python tgmedia.py
CLI mode:          python tgmedia.py -c https://t.me/channel -t video -o ./out -s 10-50
Settings:          python tgmedia.py config
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass

try:
    from rich import box
    from rich.console import Console, Group
    from rich.markup import escape
    from rich.panel import Panel
    from rich.progress import (
        BarColumn,
        DownloadColumn,
        MofNCompleteColumn,
        Progress,
        SpinnerColumn,
        TaskProgressColumn,
        TextColumn,
        TimeElapsedColumn,
        TimeRemainingColumn,
        TransferSpeedColumn,
    )
    from rich.prompt import Confirm, Prompt
    from rich.rule import Rule
    from rich.table import Table
    from rich.text import Text
    from telethon import TelegramClient, errors, utils
    from telethon.tl import types
except ImportError as exc:  # pragma: no cover
    print(f"Missing dependencies ({exc}).\nInstall them with: pip install telethon rich")
    sys.exit(1)

try:  # single source of truth for the version is pyproject.toml
    from importlib.metadata import version as _pkg_version

    __version__ = _pkg_version("tgmedia")
except Exception:  # running from a plain source checkout
    __version__ = "dev"

APP = "tgmedia"

# --------------------------------------------------------------------------- #
#  Media kinds
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class MediaKind:
    key: str
    title: str
    flt: type
    default_ext: str
    fallback_stem: str


KINDS: dict[str, MediaKind] = {
    "video": MediaKind("video", "Video", types.InputMessagesFilterVideo, ".mp4", "video"),
    "photo": MediaKind("photo", "Photo", types.InputMessagesFilterPhotos, ".jpg", "photo"),
    "music": MediaKind("music", "Music", types.InputMessagesFilterMusic, ".mp3", "audio"),
}
KIND_ALIASES = {"1": "video", "2": "photo", "3": "music"}

# Logo: block (Unicode) version and a plain-ASCII fallback for legacy consoles.
BANNER_UNICODE = r"""
████████╗ ██████╗ ███╗   ███╗███████╗██████╗ ██╗ █████╗
╚══██╔══╝██╔════╝ ████╗ ████║██╔════╝██╔══██╗██║██╔══██╗
   ██║   ██║  ███╗██╔████╔██║█████╗  ██║  ██║██║███████║
   ██║   ██║   ██║██║╚██╔╝██║██╔══╝  ██║  ██║██║██╔══██║
   ██║   ╚██████╔╝██║ ╚═╝ ██║███████╗██████╔╝██║██║  ██║
   ╚═╝    ╚═════╝ ╚═╝     ╚═╝╚══════╝╚═════╝ ╚═╝╚═╝  ╚═╝
"""
BANNER_ASCII = r"""
   __                           ___
  / /_____ _____ ___  ___  ____/ (_)___ _
 / __/ __ `/ __ `__ \/ _ \/ __  / / __ `/
/ /_/ /_/ / / / / / /  __/ /_/ / / /_/ /
\__/\__, /_/ /_/ /_/\___/\__,_/_/\__,_/
   /____/
"""
# Logo gradient: cyan -> purple -> pink
BANNER_STOPS = [(0x5F, 0xD7, 0xFF), (0x87, 0x5F, 0xFF), (0xFF, 0x5F, 0xD7)]

console = Console(highlight=False)

# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #


def config_dir() -> Path:
    override = os.environ.get("TGMEDIA_CONFIG_DIR")
    if override:
        d = Path(override).expanduser()
    else:
        if os.name == "nt":
            base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        else:
            base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        d = base / APP
    d.mkdir(parents=True, exist_ok=True)
    return d


def human_size(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def human_time(sec: float) -> str:
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m:02d}m {s:02d}s" if h else (f"{m}m {s:02d}s" if m else f"{s}s")


_BAD_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def sanitize(name: str) -> str:
    name = _BAD_CHARS.sub("_", name).strip(" .")
    return name or "file"


def short(name: str, width: int = 38) -> str:
    name = name if len(name) <= width else name[: width - 1] + "…"
    return escape(name.ljust(width))


def err(msg: str) -> None:
    console.print(f"[bold red]✖ {escape(msg)}[/]")


def ok(msg: str) -> None:
    console.print(f"[bold green]✔[/] {msg}")


def info(msg: str) -> None:
    console.print(f"[bold cyan]›[/] {msg}")


def _gradient(t: float) -> str:
    """Colour of the BANNER_STOPS gradient at position t in 0..1."""
    t = min(max(t, 0.0), 1.0) * (len(BANNER_STOPS) - 1)
    i = min(int(t), len(BANNER_STOPS) - 2)
    f = t - i
    a, b = BANNER_STOPS[i], BANNER_STOPS[i + 1]
    r, g, bl = (round(a[k] + (b[k] - a[k]) * f) for k in range(3))
    return f"#{r:02x}{g:02x}{bl:02x}"


def show_banner() -> None:
    fancy = (console.encoding or "").lower().startswith("utf") and not console.legacy_windows
    lines = [ln.rstrip() for ln in (BANNER_UNICODE if fancy else BANNER_ASCII).strip("\n").split("\n")]
    width = max(len(ln) for ln in lines)
    span = width + 2 * len(lines)  # diagonal gradient: top-left -> bottom-right

    text = Text()
    for y, line in enumerate(lines):
        for x, ch in enumerate(line):
            text.append(ch, style=f"bold {_gradient((x + 2 * y) / span)}" if ch != " " else None)
        text.append("\n")
    text.append("\n")
    text.append("Telegram media downloader", style="bold white")
    text.append("  ·  ", style="bright_black")
    text.append("video", style="bold #5fd7ff")
    text.append(" · ", style="bright_black")
    text.append("photo", style="bold #875fff")
    text.append(" · ", style="bright_black")
    text.append("music", style="bold #ff5fd7")
    text.append(f"\nv{__version__}  ·  MIT  ·  by badlinuxuser", style="italic bright_black")
    console.print(Panel(text, border_style="#875fff", box=box.ROUNDED if fancy else box.ASCII, padding=(1, 3), expand=False))


# --------------------------------------------------------------------------- #
#  Channel link and selection parsing
# --------------------------------------------------------------------------- #


def parse_target(raw: str):
    """Turn a link / username / id into something client.get_entity() understands."""
    s = raw.strip()
    m = re.match(r"^(?:https?://)?(?:t|telegram)\.me/(.+)$", s, re.I)
    if m:
        path = m.group(1).split("?")[0].strip("/")
        if path.startswith("+") or path.lower().startswith("joinchat/"):
            return "https://t.me/" + path  # private invite link
        parts = path.split("/")
        if parts[0] == "c" and len(parts) >= 2 and parts[1].isdigit():
            return types.PeerChannel(int(parts[1]))
        if parts[0] == "s" and len(parts) >= 2:
            return parts[1]
        return parts[0]
    if s.startswith("@"):
        return s[1:]
    if re.fullmatch(r"-?\d+", s):
        n = int(s)
        if n < 0:
            return n
        return types.PeerChannel(n)
    return s


def parse_selection(text: str, n: int) -> list[int]:
    """'10-50, 7, 200-, -30, all' -> sorted list of item numbers (1..n)."""
    text = text.strip().lower()
    text = re.sub(r"\s*([-–—:])\s*", r"\1", text)
    chosen: set[int] = set()
    for part in filter(None, re.split(r"[,;\s]+", text)):
        if part in ("all", "*", "a"):
            chosen.update(range(1, n + 1))
            continue
        m = re.fullmatch(r"(\d*)[-–—:](\d*)", part)
        if m and (m.group(1) or m.group(2)):
            a = int(m.group(1)) if m.group(1) else 1
            b = int(m.group(2)) if m.group(2) else n
            if a > b:
                a, b = b, a
            if a < 1 or b > n:
                raise ValueError(f"range {part} is outside 1-{n}")
            chosen.update(range(a, b + 1))
        elif part.isdigit():
            v = int(part)
            if not 1 <= v <= n:
                raise ValueError(f"number {v} is outside 1-{n}")
            chosen.add(v)
        else:
            raise ValueError(f"can't parse '{part}'")
    if not chosen:
        raise ValueError("nothing selected")
    return sorted(chosen)


def example_ranges(n: int) -> tuple[str, str, str]:
    """Selection examples scaled to the channel size, so hints never exceed 1..n."""
    first = f"1-{min(10, n)}"
    mid = max(1, n // 2)
    middle = f"{mid}-{min(n, mid + 15)}"
    tail = f"{max(1, n - 9)}-"
    return first, middle, tail


# --------------------------------------------------------------------------- #
#  Data
# --------------------------------------------------------------------------- #


@dataclass
class Item:
    idx: int
    message: object = field(repr=False)
    msg_id: int = 0
    date: str = ""
    size: int = 0
    link: str = ""
    name: str = ""


def msg_link(entity, msg_id: int) -> str:
    uname = getattr(entity, "username", None)
    if not uname:
        for u in getattr(entity, "usernames", None) or []:
            if getattr(u, "active", False):
                uname = u.username
                break
    if uname:
        return f"https://t.me/{uname}/{msg_id}"
    if isinstance(entity, types.Channel):
        return f"https://t.me/c/{entity.id}/{msg_id}"
    return ""


def build_name(msg, kind: MediaKind, idx: int, width: int) -> str:
    f = msg.file
    stem, ext = "", ""
    if f is not None:
        if f.name:
            p = Path(f.name)
            stem, ext = p.stem, p.suffix
        if kind.key == "music" and (f.title or f.performer):
            stem = " - ".join(x for x in (f.performer, f.title) if x)
        ext = ext or f.ext or ""
    ext = ext or kind.default_ext
    if not stem:
        stem = f"{kind.fallback_stem}_{msg.id}"
    return f"{idx:0{width}d}_{sanitize(stem)[:100]}{ext}"


# --------------------------------------------------------------------------- #
#  Settings: config file and the `tgmedia config` command
# --------------------------------------------------------------------------- #

CONFIG_FILE = "config.json"


@dataclass(frozen=True)
class Setting:
    key: str
    kind: str  # int | hash | phone | path | bool | choice | proxy
    default: object
    help: str
    choices: tuple = ()
    lo: int = 0
    hi: int = 0
    secret: bool = False
    example: str = ""


SETTINGS: dict[str, Setting] = {
    s.key: s
    for s in (
        Setting("api_id", "int", None, "Telegram api_id from my.telegram.org/apps", lo=1, hi=2**31 - 1, example="123456"),
        Setting("api_hash", "hash", None, "Telegram api_hash (32 hex characters)", secret=True, example="0123456789abcdef0123456789abcdef"),
        Setting("phone", "phone", None, "Phone number used to sign in (skips the question)", example="+14155550123"),
        Setting("session", "path", "session", "Session file: a bare name (kept in the config folder) or a path", example="~/.tg/work"),
        Setting("delete_session", "bool", False, "Delete the session file when tgmedia finishes (you will sign in again next time)"),
        Setting("revoke_session", "bool", False, "With delete_session: also end the session on Telegram's side (Settings > Devices)"),
        Setting("download_dir", "path", None, "Default download folder", example="~/Videos/telegram"),
        Setting("default_type", "choice", "ask", "Preselected media type", choices=("ask", "video", "photo", "music")),
        Setting("jobs", "int", 3, "Parallel downloads", lo=1, hi=16),
        Setting("retries", "int", 3, "Attempts per file before giving up", lo=1, hi=10),
        Setting("skip_existing", "bool", True, "Skip files that are already downloaded"),
        Setting("confirm", "bool", True, "Ask for confirmation before downloading"),
        Setting("banner", "bool", True, "Show the logo on start"),
        Setting("proxy", "proxy", None, "Proxy URL (needs the 'proxy' extra)", example="socks5://127.0.0.1:1080"),
    )
}

_TRUE = {"1", "true", "yes", "y", "on"}
_FALSE = {"0", "false", "no", "n", "off"}
_PROXY_SCHEMES = {"socks5": "socks5", "socks5h": "socks5", "socks4": "socks4", "http": "http", "https": "http"}


def config_path() -> Path:
    return config_dir() / CONFIG_FILE


def parse_proxy(url: str) -> dict:
    """socks5://user:pass@host:port -> dict understood by Telethon (python-socks)."""
    from urllib.parse import unquote, urlparse

    u = urlparse(url.strip())
    scheme = u.scheme.lower()
    if scheme not in _PROXY_SCHEMES:
        raise ValueError("proxy must look like socks5://host:port (socks4:// and http:// work too)")
    try:
        port = u.port
    except ValueError:
        port = None
    if not u.hostname or not port:
        raise ValueError("proxy needs a host and a port, e.g. socks5://127.0.0.1:1080")
    proxy: dict = {"proxy_type": _PROXY_SCHEMES[scheme], "addr": u.hostname, "port": port, "rdns": True}
    if u.username:
        proxy["username"] = unquote(u.username)
        proxy["password"] = unquote(u.password or "")
    return proxy


def norm_key(key: str) -> str:
    return key.strip().lower().replace("-", "_")


def coerce(key: str, text: str):
    """Validate and convert user input for a setting. Raises ValueError with a readable message."""
    s = SETTINGS[key]
    t = str(text).strip()
    if s.kind == "int":
        try:
            v = int(t)
        except ValueError:
            raise ValueError(f"{key} must be a whole number") from None
        if not s.lo <= v <= s.hi:
            raise ValueError(f"{key} must be between {s.lo} and {s.hi}")
        return v
    if s.kind == "bool":
        low = t.lower()
        if low in _TRUE:
            return True
        if low in _FALSE:
            return False
        raise ValueError(f"{key} must be on/off (also accepted: true/false, yes/no, 1/0)")
    if s.kind == "choice":
        low = t.lower()
        if low not in s.choices:
            raise ValueError(f"{key} must be one of: {', '.join(s.choices)}")
        return low
    if s.kind == "hash":
        if not re.fullmatch(r"[0-9a-fA-F]{32}", t):
            raise ValueError("api_hash must be 32 hexadecimal characters")
        return t.lower()
    if s.kind == "phone":
        digits = re.sub(r"[\s\-().]", "", t)
        if not re.fullmatch(r"\+?\d{6,15}", digits):
            raise ValueError("phone must be in international format, e.g. +14155550123")
        return digits if digits.startswith("+") else "+" + digits
    if s.kind == "proxy":
        parse_proxy(t)
        return t
    if not t:  # path
        raise ValueError(f"{key} can't be empty (use `tgmedia config unset {key}` to reset it)")
    return t


def load_config() -> dict:
    p = config_path()
    if not p.exists():
        return {}
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("top level must be an object")
    except Exception as e:  # noqa: BLE001
        backup = p.with_suffix(".json.bak")
        try:
            p.replace(backup)
            where = f" (saved as {backup.name})"
        except OSError:
            where = ""
        console.print(f"[yellow]⚠ Config file was damaged and has been reset{escape(where)}: {escape(str(e))}[/]")
        return {}
    cfg: dict = {}
    for k, v in raw.items():
        if k in SETTINGS and v is not None:
            try:
                cfg[k] = coerce(k, str(v))
            except ValueError as e:
                console.print(f"[yellow]⚠ Ignoring invalid '{escape(k)}' in the config: {escape(str(e))}[/]")
        else:
            cfg[k] = v  # unknown keys are preserved
    return cfg


def save_config(cfg: dict) -> None:
    p = config_path()
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)  # holds api_hash and phone; no-op on Windows
    except OSError:
        pass
    tmp.replace(p)


def mask_proxy(url: str) -> str:
    return re.sub(r"(://[^:/@]+:)[^@]*@", r"\1***@", url)


def display_value(s: Setting, value, reveal: bool = False) -> str:
    if isinstance(value, bool):
        return "[bold green]on[/]" if value else "[yellow]off[/]"
    text = str(value)
    if s.secret and not reveal:
        text = text[:4] + "…"
    elif s.kind == "proxy" and not reveal:
        text = mask_proxy(text)
    return f"[bold green]{escape(text)}[/]"


def default_text(s: Setting) -> str:
    if s.default is None:
        return "not set"
    if isinstance(s.default, bool):
        return "on" if s.default else "off"
    return str(s.default)


def config_table(cfg: dict, reveal: bool = False, numbered: bool = False) -> Table:
    t = Table(box=box.SIMPLE_HEAVY, header_style="bold magenta", expand=False, pad_edge=False)
    if numbered:
        t.add_column("#", justify="right", style="bold yellow", no_wrap=True)
    t.add_column("Setting", style="bold cyan", no_wrap=True)
    t.add_column("Value", no_wrap=True)
    t.add_column("Description", style="white", max_width=58)
    for i, s in enumerate(SETTINGS.values(), 1):
        if s.key in cfg:
            val = display_value(s, cfg[s.key], reveal)
        else:
            val = f"[dim]{escape(default_text(s))}[/]" + ("" if s.default is None else " [dim](default)[/]")
        row = ([str(i)] if numbered else []) + [s.key, val, escape(s.help)]
        t.add_row(*row)
    return t


def _settings_epilog() -> str:
    lines = ["settings:"]
    for s in SETTINGS.values():
        lines.append(f"  {s.key:<15} {s.help}")
    lines += [
        "",
        "examples:",
        "  tgmedia config                         interactive menu",
        "  tgmedia config set api_id 123456",
        "  tgmedia config set delete_session on",
        "  tgmedia config set session ~/.tg/work   keep the session elsewhere",
        "  tgmedia config unset proxy              back to the default",
        "",
        "Precedence: command-line flags > environment variables > config file > defaults.",
    ]
    return "\n".join(lines)


def edit_setting(cfg: dict, key: str) -> bool:
    """Ask for a new value for one setting and save it. Returns True if something changed."""
    s = SETTINGS[key]
    details = [f"[bold]{key}[/]  [dim]{escape(s.help)}[/]"]
    if s.example:
        details.append(f"[dim]Example: {escape(s.example)}[/]")
    details.append(f"[dim]Default: {escape(default_text(s))}[/]")
    console.print(Panel("\n".join(details), border_style="cyan", box=box.ROUNDED, expand=False))

    cur = cfg.get(key, s.default)
    if s.kind == "bool":
        value = Confirm.ask(f"[bold cyan]{key}[/]", default=bool(cur))
    elif s.kind == "choice":
        value = Prompt.ask(f"[bold cyan]{key}[/]", choices=list(s.choices), default=str(cur))
    else:
        while True:
            text = Prompt.ask(f"[bold cyan]{key}[/] [dim](Enter keeps the current value)[/]", default="", show_default=False)
            if not text.strip():
                return False
            try:
                value = coerce(key, text)
                break
            except ValueError as e:
                err(str(e))
    if cfg.get(key) == value:
        return False
    cfg[key] = value
    save_config(cfg)
    ok(f"{key} = {display_value(s, value)}")
    if key == "delete_session" and value:
        info("[dim]The session file will be removed after each run, so you will sign in again next time.[/]")
    if key == "session":
        info("[dim]An existing session file is not moved - sign in again or copy it to the new location.[/]")
    return True


def config_menu() -> int:
    cfg = load_config()
    keys = list(SETTINGS)
    console.print(
        Panel(
            f"[bold]{escape(str(config_path()))}[/]\n"
            "[dim]Changes are saved immediately. You can also script this: "
            "[bold]tgmedia config set KEY VALUE[/][/]",
            title="[bold magenta]Settings",
            border_style="magenta",
            box=box.ROUNDED,
            expand=False,
        )
    )
    while True:
        console.print(config_table(cfg, numbered=True))
        text = Prompt.ask(
            "[bold cyan]Setting[/] [dim](number or name to edit · -number to reset to default · q to quit)[/]",
            default="q",
            show_default=False,
        ).strip()
        low = text.lower()
        if low in ("q", "quit", "exit", ""):
            return 0
        reset = low.startswith("-") and low[1:].isdigit()
        token = low[1:] if reset else low
        if token.isdigit() and 1 <= int(token) <= len(keys):
            key = keys[int(token) - 1]
        elif norm_key(token) in SETTINGS:
            key = norm_key(token)
        else:
            err(f"Pick a number from 1 to {len(keys)} or a setting name")
            continue
        if reset:
            if key in cfg:
                del cfg[key]
                save_config(cfg)
            ok(f"{key} reset to default")
        else:
            edit_setting(cfg, key)


def config_main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(
        prog="tgmedia config",
        description="View and change tgmedia settings. Without a command, opens an interactive menu.",
        epilog=_settings_epilog(),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = p.add_subparsers(dest="cmd", metavar="COMMAND")
    sp = sub.add_parser("show", help="show all settings")
    sp.add_argument("--reveal", action="store_true", help="show secrets (api_hash, proxy password) in full")
    sub.add_parser("menu", help="interactive menu (default)")
    sp = sub.add_parser("get", help="print one value")
    sp.add_argument("key")
    sp = sub.add_parser("set", help="set a value:  set KEY VALUE  or  set KEY=VALUE")
    sp.add_argument("key")
    sp.add_argument("value", nargs="?")
    sp = sub.add_parser("unset", help="reset a setting to its default")
    sp.add_argument("key")
    sub.add_parser("path", help="print the config file location")
    sp = sub.add_parser("reset", help="delete the config file (sessions are kept)")
    sp.add_argument("-y", "--yes", action="store_true", help="don't ask for confirmation")
    a = p.parse_args(argv)
    cmd = a.cmd or "menu"

    if cmd == "path":
        print(config_path())
        return 0

    if cmd == "reset":
        if not config_path().exists():
            info("Nothing to reset - no config file yet")
            return 0
        if not a.yes and not Confirm.ask(f"[bold cyan]Delete[/] {escape(str(config_path()))}?", default=False):
            return 0
        config_path().unlink()
        ok("Config file deleted (session files were not touched)")
        return 0

    if cmd == "menu":
        if not sys.stdin.isatty():
            err("The interactive menu needs a terminal. Use `tgmedia config show` or `tgmedia config set KEY VALUE`.")
            return 2
        return config_menu()

    cfg = load_config()
    if cmd == "show":
        console.print(config_table(cfg, reveal=a.reveal))
        console.print(f"[dim]{escape(str(config_path()))}[/]", soft_wrap=True)
        return 0

    key_arg, value_arg = getattr(a, "key"), getattr(a, "value", None)
    if cmd == "set" and value_arg is None and "=" in key_arg:
        key_arg, value_arg = key_arg.split("=", 1)
    key = norm_key(key_arg)
    if key not in SETTINGS:
        err(f"Unknown setting '{key_arg}'. Known settings: {', '.join(SETTINGS)}")
        return 2
    s = SETTINGS[key]

    if cmd == "get":
        value = cfg.get(key, s.default)
        print("" if value is None else (("on" if value else "off") if isinstance(value, bool) else value))
        return 0

    if cmd == "unset":
        if key in cfg:
            del cfg[key]
            save_config(cfg)
        ok(f"{key} reset to default ({escape(default_text(s))})")
        return 0

    # set
    if value_arg is None:
        err(f"Usage: tgmedia config set {key} VALUE")
        return 2
    try:
        value = coerce(key, value_arg)
    except ValueError as e:
        err(str(e))
        return 2
    cfg[key] = value
    save_config(cfg)
    ok(f"{key} = {display_value(s, value)}")
    return 0


# --------------------------------------------------------------------------- #
#  Session files
# --------------------------------------------------------------------------- #


def session_base(args, cfg: dict) -> Path:
    """Path of the session file without the '.session' suffix (Telethon adds it)."""
    raw = args.session or os.environ.get("TGMEDIA_SESSION") or cfg.get("session") or SETTINGS["session"].default
    p = Path(str(raw).strip()).expanduser()
    if p.suffix == ".session":
        p = p.with_suffix("")
    if len(p.parts) == 1 and not p.is_absolute():
        p = config_dir() / p  # a bare name lives in the config folder
    else:
        p = p.resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def remove_session_files(base: Path) -> bool:
    removed = False
    if base.parent.is_dir():
        for f in base.parent.iterdir():
            if f.name == base.name + ".session" or f.name.startswith(base.name + ".session-"):
                try:
                    f.unlink()
                    removed = True
                except OSError:
                    pass
    return removed


# --------------------------------------------------------------------------- #
#  Authorization
# --------------------------------------------------------------------------- #


def load_api(args, cfg: dict) -> tuple[int, str]:
    api_id = args.api_id or os.environ.get("TG_API_ID") or cfg.get("api_id")
    api_hash = args.api_hash or os.environ.get("TG_API_HASH") or cfg.get("api_hash")
    if not (api_id and api_hash):
        console.print(
            Panel(
                "You need the [bold]api_id[/] and [bold]api_hash[/] of your Telegram application.\n"
                "Get them at [link=https://my.telegram.org/apps]https://my.telegram.org/apps[/link]\n"
                "\n"
                "[bold yellow]Tip:[/] everything can be configured up front instead of typed here:\n"
                "  [bold cyan]tgmedia config[/]                     interactive settings menu\n"
                "  [bold cyan]tgmedia config set api_id 123456[/]\n"
                "  [bold cyan]tgmedia config set api_hash <hash>[/]\n"
                "[dim]Other ways: --api-id / --api-hash flags, or TG_API_ID / TG_API_HASH environment variables.\n"
                f"What you enter now is saved to {escape(str(config_path()))} and won't be asked again.[/]",
                title="[bold yellow]API credentials",
                border_style="yellow",
                box=box.ROUNDED,
            )
        )
        while True:
            try:
                api_id = coerce("api_id", Prompt.ask("[bold cyan]api_id[/]"))
                break
            except ValueError as e:
                err(str(e))
        while True:
            try:
                api_hash = coerce("api_hash", Prompt.ask("[bold cyan]api_hash[/]"))
                break
            except ValueError as e:
                err(str(e))
        cfg["api_id"], cfg["api_hash"] = api_id, api_hash
        save_config(cfg)
        ok("Saved. Change it any time with [bold cyan]tgmedia config[/]")
    return int(api_id), str(api_hash).strip()


async def login(client: TelegramClient, phone: str | None) -> None:
    await client.connect()
    if await client.is_user_authorized():
        me = await client.get_me()
        ok(f"Signed in as [bold]{escape(utils.get_display_name(me))}[/]")
        return

    console.print(Rule("[bold magenta]Sign in", style="magenta"))
    if not phone:
        console.print("[dim]Tip: save your number with `tgmedia config set phone +14155550123` to skip this question.[/]")
    while True:
        phone = phone or Prompt.ask("[bold cyan]Phone[/] [dim](international format, e.g. +14155550123)[/]")
        try:
            await client.send_code_request(phone)
            break
        except errors.PhoneNumberInvalidError:
            err("Invalid phone number")
            phone = None
        except errors.FloodWaitError as e:
            raise SystemExit(f"Too many attempts, try again in {e.seconds} s")

    info("Code sent to your Telegram app (or by SMS)")
    while True:
        code = Prompt.ask("[bold cyan]Code[/]").strip().replace(" ", "")
        try:
            await client.sign_in(phone, code)
            break
        except errors.PhoneCodeInvalidError:
            err("Invalid code, try again")
        except errors.PhoneCodeExpiredError:
            await client.send_code_request(phone)
            err("The code has expired, a new one was sent")
        except errors.SessionPasswordNeededError:
            while True:
                pwd = Prompt.ask("[bold cyan]Two-factor password[/]", password=True)
                try:
                    await client.sign_in(password=pwd)
                    break
                except errors.PasswordHashInvalidError:
                    err("Wrong password")
            break
    me = await client.get_me()
    ok(f"Signed in as [bold]{escape(utils.get_display_name(me))}[/]")


# --------------------------------------------------------------------------- #
#  Channel, scanning, tables
# --------------------------------------------------------------------------- #


async def resolve_entity(client: TelegramClient, raw: str):
    target = parse_target(raw)
    try:
        return await client.get_entity(target)
    except ValueError:
        # entity isn't in the session cache yet - load dialogs and retry
        await client.get_dialogs()
        return await client.get_entity(target)


async def scan(client: TelegramClient, entity, kind: MediaKind) -> list[Item]:
    flt = kind.flt()
    total = (await client.get_messages(entity, limit=0, filter=flt)).total or 0
    msgs = []
    with Progress(
        SpinnerColumn(style="cyan"),
        TextColumn("[bold cyan]Scanning channel"),
        BarColumn(bar_width=None, complete_style="cyan", finished_style="bright_green"),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    ) as pg:
        task = pg.add_task("scan", total=total or None)
        async for m in client.iter_messages(entity, filter=flt, reverse=True):
            if not m.media:
                continue
            msgs.append(m)
            pg.advance(task)

    width = max(3, len(str(len(msgs))))
    items: list[Item] = []
    for i, m in enumerate(msgs, 1):
        items.append(
            Item(
                idx=i,
                message=m,
                msg_id=m.id,
                date=m.date.astimezone().strftime("%Y-%m-%d %H:%M"),
                size=(m.file.size or 0) if m.file else 0,
                link=msg_link(entity, m.id),
                name=build_name(m, kind, i, width),
            )
        )
    return items


def items_table(items: list[Item], title: str | None = None) -> Table:
    t = Table(box=box.SIMPLE_HEAVY, header_style="bold magenta", title=title, title_style="bold", expand=False)
    t.add_column("#", justify="right", style="bold yellow", no_wrap=True)
    t.add_column("Date", style="cyan", no_wrap=True)
    t.add_column("File", style="white", overflow="ellipsis", max_width=42, no_wrap=True)
    t.add_column("Size", justify="right", style="green", no_wrap=True)
    t.add_column("Link", style="blue", no_wrap=True, overflow="ignore")
    for it in items:
        t.add_row(str(it.idx), it.date, escape(it.name), human_size(it.size) if it.size else "-", it.link or "-")
    return t


def show_summary(entity, kind: MediaKind, items: list[Item]) -> None:
    total = sum(i.size for i in items)
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="bold cyan")
    grid.add_column()
    grid.add_row("Channel", f"[bold]{escape(utils.get_display_name(entity))}[/]")
    grid.add_row("Type", kind.title)
    grid.add_row("Found", f"[bold green]{len(items)}[/] item(s)")
    grid.add_row("Total size", f"[bold]{human_size(total)}[/]")
    if items:
        grid.add_row("Oldest (#1)", items[0].date)
        grid.add_row(f"Newest (#{len(items)})", items[-1].date)
    console.print(Panel(grid, title="[bold green]Scan result", border_style="green", box=box.ROUNDED))


def show_preview(items: list[Item]) -> None:
    if len(items) <= 14:
        console.print(items_table(items))
        return
    console.print(items_table(items[:5], title="Oldest"))
    console.print(f"[dim]   … {len(items) - 10} more …[/]")
    console.print(items_table(items[-5:], title="Newest"))


def save_links(items: list[Item], path: Path) -> None:
    with path.open("w", encoding="utf-8") as f:
        for it in items:
            f.write(f"{it.idx}\t{it.link}\t{it.name}\n")
    ok(f"Links saved to [underline]{escape(str(path))}[/]")


def ask_selection(items: list[Item], outdir: Path, kind: MediaKind) -> list[Item]:
    n = len(items)
    first, middle, tail = example_ranges(n)
    help_grid = Table.grid(padding=(0, 2))
    help_grid.add_column(style="bold yellow", no_wrap=True)
    help_grid.add_column(no_wrap=True)
    help_grid.add_column(style="dim", no_wrap=True)
    help_grid.add_row("FROM-TO", "a range, both ends included", f"e.g. [bold yellow]{first}[/] or [bold yellow]{middle}[/]")
    help_grid.add_row("a, b, c", "several parts at once", f"e.g. [bold yellow]{first}, 3, {middle}[/]")
    help_grid.add_row("FROM-", "from a number to the newest", f"e.g. [bold yellow]{tail}[/]")
    help_grid.add_row("-TO", "from the oldest up to a number", "e.g. [bold yellow]-30[/] (the first 30)")
    help_grid.add_row("all", "everything", "")
    console.print(
        Panel(
            Group(
                Text.from_markup(f"Choose items by number [dim](1…{n}, oldest first)[/]\n"),
                help_grid,
                Text.from_markup(
                    "\n[dim]Commands: [bold]list[/] - full table with links, [bold]links[/] - save links to a file, "
                    "[bold]q[/] - quit[/]"
                ),
            ),
            title="[bold magenta]What to download?",
            border_style="magenta",
            box=box.ROUNDED,
        )
    )
    while True:
        text = Prompt.ask("[bold cyan]Selection[/]").strip()
        low = text.lower()
        if low in ("q", "quit", "exit"):
            raise SystemExit(0)
        if low == "list":
            with console.pager(styles=True):
                console.print(items_table(items))
            continue
        if low == "links":
            outdir.mkdir(parents=True, exist_ok=True)
            save_links(items, outdir / f"links_{kind.key}.txt")
            continue
        try:
            nums = parse_selection(text, n)
        except ValueError as e:
            err(str(e))
            continue
        return [items[i - 1] for i in nums]


# --------------------------------------------------------------------------- #
#  Download
# --------------------------------------------------------------------------- #


@dataclass
class Stats:
    done: int = 0
    skipped: int = 0
    failed: list[Item] = field(default_factory=list)
    bytes: int = 0


async def download_items(
    client: TelegramClient,
    items: list[Item],
    outdir: Path,
    jobs: int,
    retries: int = 3,
    skip_existing: bool = True,
) -> Stats:
    outdir.mkdir(parents=True, exist_ok=True)
    stats = Stats()
    sem = asyncio.Semaphore(max(1, jobs))
    total_bytes = sum(i.size for i in items)
    n = len(items)
    t0 = time.monotonic()

    progress = Progress(
        SpinnerColumn(style="cyan"),
        TextColumn("{task.description}"),
        BarColumn(bar_width=None, complete_style="green", finished_style="bright_green", pulse_style="cyan"),
        TaskProgressColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        console=console,
        expand=True,
    )

    def overall_desc() -> str:
        finished = stats.done + stats.skipped + len(stats.failed)
        return f"[bold magenta]{'Total ' + f'{finished}/{n}':<38}[/]"

    with progress:
        overall = progress.add_task(overall_desc(), total=total_bytes or None)

        async def worker(it: Item) -> None:
            async with sem:
                final = outdir / it.name
                part = outdir / (it.name + ".part")
                if skip_existing and final.exists() and (not it.size or final.stat().st_size == it.size):
                    stats.skipped += 1
                    progress.advance(overall, it.size)
                    progress.update(overall, description=overall_desc())
                    progress.console.print(f"[yellow]↷[/] [dim]{escape(it.name)} - already downloaded[/]")
                    return

                tid = progress.add_task(f"[cyan]{short(it.name)}[/]", total=it.size or None)
                state = {"last": 0}

                def cb(cur: int, tot: int) -> None:
                    delta = cur - state["last"]
                    state["last"] = cur
                    progress.update(tid, completed=cur, total=tot or it.size or None)
                    progress.advance(overall, delta)

                success, last_error = False, ""
                try:
                    for attempt in range(1, retries + 1):
                        try:
                            await client.download_media(it.message, file=str(part), progress_callback=cb)
                            part.replace(final)
                            success = True
                            break
                        except errors.FloodWaitError as e:
                            last_error = f"FloodWait {e.seconds}s"
                            await asyncio.sleep(e.seconds + 1)
                        except asyncio.CancelledError:
                            raise
                        except Exception as e:  # noqa: BLE001
                            last_error = f"{type(e).__name__}: {e}"
                            await asyncio.sleep(2 * attempt)
                        # roll back progress before retrying
                        progress.advance(overall, -state["last"])
                        state["last"] = 0
                        progress.update(tid, completed=0)
                        part.unlink(missing_ok=True)
                finally:
                    if not success:
                        part.unlink(missing_ok=True)
                    progress.remove_task(tid)

                if success:
                    stats.done += 1
                    stats.bytes += final.stat().st_size
                    progress.console.print(f"[bold green]✔[/] {escape(it.name)} [dim]({human_size(final.stat().st_size)})[/]")
                else:
                    stats.failed.append(it)
                    progress.console.print(f"[bold red]✖[/] {escape(it.name)} [red]{escape(last_error)}[/]")
                progress.update(overall, description=overall_desc())

        await asyncio.gather(*(worker(it) for it in items))

    elapsed = time.monotonic() - t0
    speed = stats.bytes / elapsed if elapsed > 0 else 0

    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="bold cyan")
    grid.add_column()
    grid.add_row("Downloaded", f"[bold green]{stats.done}[/] ({human_size(stats.bytes)})")
    grid.add_row("Skipped", f"[yellow]{stats.skipped}[/]")
    grid.add_row("Errors", f"[{'bold red' if stats.failed else 'green'}]{len(stats.failed)}[/]")
    grid.add_row("Time", human_time(elapsed))
    grid.add_row("Avg speed", f"{human_size(speed)}/s")
    grid.add_row("Folder", f"[underline]{escape(str(outdir))}[/]")
    console.print(
        Panel(
            grid,
            title="[bold green]Done" if not stats.failed else "[bold yellow]Finished with errors",
            border_style="green" if not stats.failed else "yellow",
            box=box.ROUNDED,
        )
    )
    if stats.failed:
        console.print("[red]Failed:[/] " + ", ".join(f"#{i.idx}" for i in stats.failed))
    return stats


# --------------------------------------------------------------------------- #
#  Main flow
# --------------------------------------------------------------------------- #


def ask_kind(default: str = "1") -> MediaKind:
    t = Table.grid(padding=(0, 2))
    t.add_row("[bold yellow]1[/]", "[bold]Video[/]")
    t.add_row("[bold yellow]2[/]", "[bold]Photo[/]")
    t.add_row("[bold yellow]3[/]", "[bold]Music[/]")
    console.print(t)
    choice = Prompt.ask("[bold cyan]Media type[/]", choices=["1", "2", "3", "video", "photo", "music"], default=default)
    return KINDS[KIND_ALIASES.get(choice, choice)]


async def run(args) -> int:
    cfg = load_config()
    if cfg.get("banner", True):
        show_banner()
    base = session_base(args, cfg)

    # --- logout ---
    if args.logout:
        removed = remove_session_files(base)
        (ok if removed else info)("Session removed" if removed else "No saved session found")
        return 0

    interactive = not (args.channel and args.type and args.output and (args.select or args.list_only))

    # --- settings: flags > environment > config > defaults ---
    jobs = args.jobs or cfg.get("jobs", SETTINGS["jobs"].default)
    retries = cfg.get("retries", SETTINGS["retries"].default)
    skip_existing = cfg.get("skip_existing", True)
    confirm = cfg.get("confirm", True)
    phone = args.phone or os.environ.get("TG_PHONE") or cfg.get("phone")
    delete_session = args.delete_session if args.delete_session is not None else cfg.get("delete_session", False)
    revoke_session = cfg.get("revoke_session", False)
    proxy_url = args.proxy or os.environ.get("TGMEDIA_PROXY") or cfg.get("proxy")

    proxy = None
    if proxy_url:
        try:
            proxy = parse_proxy(proxy_url)
            import python_socks  # noqa: F401
        except ValueError as e:
            err(f"Invalid proxy: {e}")
            return 2
        except ImportError:
            err("Proxy support is not installed. Run: pip install \"tgmedia[proxy]\"  (or: pip install python-socks[asyncio])")
            return 2

    # --- parameters ---
    if not args.output:
        default_dir = cfg.get("download_dir") or str(Path.cwd() / "downloads")
        args.output = Prompt.ask("[bold cyan]Download folder[/]", default=default_dir)
    outdir = Path(args.output).expanduser().resolve()

    channel_from_prompt = False
    if not args.channel:
        args.channel = Prompt.ask("[bold cyan]Channel link[/] [dim](t.me/…, @username)[/]")
        channel_from_prompt = True
    default_type = cfg.get("default_type", "ask")
    kind = KINDS[args.type] if args.type else ask_kind(default_type if default_type in KINDS else "1")

    api_id, api_hash = load_api(args, cfg)
    client = TelegramClient(str(base), api_id, api_hash, proxy=proxy)

    try:
        await login(client, phone)

        # --- channel ---
        while True:
            try:
                with console.status("[cyan]Looking up the channel…", spinner="dots"):
                    entity = await resolve_entity(client, args.channel)
                break
            except Exception as e:  # noqa: BLE001
                err(f"Could not open the channel: {e}")
                if not channel_from_prompt:
                    return 2
                args.channel = Prompt.ask("[bold cyan]Channel link[/]")

        items = await scan(client, entity, kind)
        if not items:
            err(f"No {kind.title.lower()} found in this channel")
            return 1

        show_summary(entity, kind, items)

        if args.list_only:
            console.print(items_table(items))
            outdir.mkdir(parents=True, exist_ok=True)
            save_links(items, outdir / f"links_{kind.key}.txt")
            return 0

        if args.select:
            try:
                chosen = [items[i - 1] for i in parse_selection(args.select, len(items))]
            except ValueError as e:
                err(f"Invalid --select: {e}")
                return 2
        else:
            show_preview(items)
            chosen = ask_selection(items, outdir, kind)

        size = sum(i.size for i in chosen)
        info(f"Selected [bold]{len(chosen)}[/] file(s), ~[bold]{human_size(size)}[/] → [underline]{escape(str(outdir))}[/]")
        if interactive and confirm and not args.yes and not Confirm.ask("[bold cyan]Start download?[/]", default=True):
            return 0

        stats = await download_items(client, chosen, outdir, jobs, retries=retries, skip_existing=skip_existing)
        return 1 if stats.failed else 0
    finally:
        if delete_session:
            if revoke_session:
                try:
                    await client.log_out()  # ends the session on Telegram's side and drops the local file
                except Exception as e:  # noqa: BLE001
                    console.print(f"[yellow]⚠ Could not end the session on Telegram: {escape(str(e))}[/]")
            await client.disconnect()
            remove_session_files(base)
            info("Session deleted [dim](delete_session is on)[/]")
        else:
            await client.disconnect()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog=APP,
        description="Download media from Telegram channels. Run without arguments for the interactive mode.",
        epilog="Settings (api_id, api_hash, session, phone, ...): run `tgmedia config`, or `tgmedia config --help`.\n"
        "Example: tgmedia -c https://t.me/channel -t photo -o ./photos -s 10-50 -j 4",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("-c", "--channel", help="channel link / @username / invite link")
    p.add_argument("-t", "--type", choices=list(KINDS), help="media type: video, photo or music")
    p.add_argument("-o", "--output", help="download folder")
    p.add_argument(
        "-s", "--select",
        help="what to download: numbers and ranges, e.g. '5', '10-50', '100-' (to the end), '-30' (first 30), "
        "'1-10,40-60,99', or 'all'",
    )
    p.add_argument("-j", "--jobs", type=int, help="parallel downloads (default: from config, 3)")
    p.add_argument("--list-only", action="store_true", help="only list the media and save the links")
    p.add_argument("-y", "--yes", action="store_true", help="don't ask for confirmation")
    p.add_argument("--phone", help="phone number for sign-in (or env TG_PHONE)")
    p.add_argument("--api-id", help="Telegram api_id (or env TG_API_ID)")
    p.add_argument("--api-hash", help="Telegram api_hash (or env TG_API_HASH)")
    p.add_argument("--session", help="session name or file path (or env TGMEDIA_SESSION; default: session)")
    p.add_argument(
        "--delete-session", action=argparse.BooleanOptionalAction, default=None,
        help="delete the session file when finished (overrides the config)",
    )
    p.add_argument("--proxy", help="proxy URL, e.g. socks5://127.0.0.1:1080 (or env TGMEDIA_PROXY)")
    p.add_argument("--logout", action="store_true", help="delete the saved session and exit")
    p.add_argument("-V", "--version", action="version", version=f"{APP} {__version__}")
    return p


def main() -> None:
    argv = sys.argv[1:]
    try:
        if argv and argv[0] == "config":
            code = config_main(argv[1:])
        else:
            code = asyncio.run(run(build_parser().parse_args(argv)))
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Interrupted by user[/]")
        code = 130
    except SystemExit as e:
        if isinstance(e.code, str):
            err(e.code)
            code = 1
        else:
            code = e.code or 0
    except EOFError:
        err("Input was closed before the question was answered")
        code = 1
    except Exception as e:  # noqa: BLE001
        err(f"{type(e).__name__}: {e}")
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
