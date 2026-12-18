#!/usr/bin/env node
"use strict";

/**
 * tgmedia launcher.
 *
 * The program itself is written in Python. This launcher makes `npm install -g tgmedia`
 * work on its own:
 *
 *   1. TGMEDIA_PYTHON=/path/to/python  -> use that interpreter (it must have tgmedia installed)
 *   2. a Python 3.9+ on PATH that already has the `tgmedia` package -> use it
 *   3. otherwise, on first run, create a private virtualenv in the user cache folder,
 *      `pip install tgmedia==<this npm package's version>` into it, and use that.
 *
 * Environment variables:
 *   TGMEDIA_PYTHON    interpreter to use (step 1)
 *   TGMEDIA_PIP_SPEC  requirement to install in step 3 (default: "tgmedia[proxy]==<version>")
 *   TGMEDIA_NPM_HOME  where the private environment lives
 */
const { spawnSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const VERSION = require("../package.json").version;
const args = process.argv.slice(2);
const env = process.env;
const isWin = process.platform === "win32";
const tty = process.stderr.isTTY;
const red = (s) => (tty ? `\x1b[31m${s}\x1b[0m` : s);
const cyan = (s) => (tty ? `\x1b[36m${s}\x1b[0m` : s);

// Ignore the current folder so a stray ./tgmedia.py can't be mistaken for the installed package.
const PROBE = "import sys; sys.path[:] = [p for p in sys.path if p not in ('', '.')]; import tgmedia";
const VERSION_OK = "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)";

function quiet(cmd, argv) {
  const r = spawnSync(cmd, argv, { stdio: "ignore" });
  return !r.error && r.status === 0;
}

function launch(cmd, pre) {
  const r = spawnSync(cmd, [...pre, "-m", "tgmedia", ...args], { stdio: "inherit" });
  if (r.error) {
    console.error(red(`tgmedia: could not start Python: ${r.error.message}`));
    process.exit(1);
  }
  process.exit(r.status === null ? (r.signal === "SIGINT" ? 130 : 1) : r.status);
}

function cacheRoot() {
  if (env.TGMEDIA_NPM_HOME) return env.TGMEDIA_NPM_HOME;
  if (isWin) return path.join(env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local"), "tgmedia-npm");
  return path.join(env.XDG_CACHE_HOME || path.join(os.homedir(), ".cache"), "tgmedia-npm");
}

function fail(lines) {
  for (const l of lines) console.error(l);
  process.exit(1);
}

// --- 1. explicit interpreter -------------------------------------------------
if (env.TGMEDIA_PYTHON) {
  if (!quiet(env.TGMEDIA_PYTHON, ["-c", PROBE])) {
    fail([
      red(`tgmedia: TGMEDIA_PYTHON (${env.TGMEDIA_PYTHON}) can't import the tgmedia package.`),
      `Install it there:  ${env.TGMEDIA_PYTHON} -m pip install tgmedia`,
    ]);
  }
  launch(env.TGMEDIA_PYTHON, []);
}

// --- 2. a system Python that already has tgmedia -----------------------------
const candidates = isWin
  ? [["py", ["-3"]], ["python", []], ["python3", []]]
  : [["python3", []], ["python", []]];

let base = null; // first usable Python 3.9+, used to build the private environment
for (const [cmd, pre] of candidates) {
  if (!quiet(cmd, [...pre, "-c", VERSION_OK])) continue;
  base = base || [cmd, pre];
  if (quiet(cmd, [...pre, "-c", PROBE])) launch(cmd, pre);
}

if (!base) {
  fail([
    red("tgmedia: Python 3.9 or newer was not found."),
    "Install Python from https://www.python.org/downloads/ (on Windows tick \"Add python.exe to PATH\"), then run tgmedia again.",
  ]);
}

// --- 3. private virtualenv ---------------------------------------------------
const venvDir = path.join(cacheRoot(), `venv-${VERSION}`);
const venvPy = isWin ? path.join(venvDir, "Scripts", "python.exe") : path.join(venvDir, "bin", "python");

if (!(fs.existsSync(venvPy) && quiet(venvPy, ["-c", PROBE]))) {
  console.error(cyan("tgmedia: first run - setting up a private Python environment (one time, needs internet)..."));
  fs.rmSync(venvDir, { recursive: true, force: true });
  fs.mkdirSync(path.dirname(venvDir), { recursive: true });

  const [cmd, pre] = base;
  let r = spawnSync(cmd, [...pre, "-m", "venv", venvDir], { stdio: "inherit" });
  if (r.error || r.status !== 0) {
    fs.rmSync(venvDir, { recursive: true, force: true });
    fail([
      red("tgmedia: could not create a virtual environment."),
      "On Debian/Ubuntu install the venv module first:  sudo apt install python3-venv",
      "Or install tgmedia yourself:  pipx install tgmedia",
    ]);
  }

  const spec = env.TGMEDIA_PIP_SPEC || `tgmedia[proxy]==${VERSION}`;
  r = spawnSync(venvPy, ["-m", "pip", "install", "--quiet", "--disable-pip-version-check", spec], { stdio: "inherit" });
  if (r.error || r.status !== 0) {
    fs.rmSync(venvDir, { recursive: true, force: true });
    fail([
      red(`tgmedia: pip could not install "${spec}".`),
      `Check your internet connection and that tgmedia ${VERSION} exists on PyPI, or install it yourself:  pipx install tgmedia`,
    ]);
  }
  console.error(cyan("tgmedia: ready.\n"));
}

launch(venvPy, []);
