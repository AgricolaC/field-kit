#!/usr/bin/env python3
"""dashboard_launchd.py —— Per-user macOS LaunchAgent for the Study Dashboard (ADR-0045).

`install` writes ~/Library/LaunchAgents/com.understory.study-dashboard.plist and
loads it with launchctl, so `study_cli.py serve` runs on 127.0.0.1 from login and
launchd restarts it if it exits. The agent always passes --no-open: a daemon
never opens a browser tab.

    dashboard_launchd.py install   [--vault V] [--port P] [--python PY]
    dashboard_launchd.py uninstall
    dashboard_launchd.py status    [--vault V] [--port P]
    dashboard_launchd.py plist     [--vault V] [--port P] [--python PY]

`plist` prints the XML that `install` would write and touches nothing. The plist
is built with plistlib, never by string templating. Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import os
import plistlib
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

LABEL = "com.understory.study-dashboard"
HOST = "127.0.0.1"
DEFAULT_PORT = 47321
DEFAULT_VAULT = Path.home() / "Documents" / "Obsidian Vault"
DEFAULT_PYTHON = Path.home() / ".understory-venv" / "bin" / "python"
PLIST_PATH = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
HTTP_WAIT_SECONDS = 10.0


class LaunchdError(Exception):
    pass


def _domain() -> str:
    return f"gui/{os.getuid()}"


def _launchctl(*args: str) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def resolve_port(vault: Path, explicit: Optional[int]) -> int:
    """--port, else dashboard.port from the vault config, else 47321."""
    port = DEFAULT_PORT
    if explicit is not None:
        port = explicit
    else:
        config = vault / ".understory" / "vault_config.json"
        if config.is_file():
            try:
                raw = json.loads(config.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise LaunchdError(f"cannot read {config}: {exc}") from exc
            dashboard = raw.get("dashboard") if isinstance(raw, dict) else None
            value = dashboard.get("port") if isinstance(dashboard, dict) else None
            if value is not None:
                try:
                    port = int(value)
                except (TypeError, ValueError) as exc:
                    raise LaunchdError(f"dashboard.port is not an integer in {config}: {value!r}") from exc
    if not 1 <= port <= 65535:
        raise LaunchdError(f"port out of range: {port}")
    return port


def build_plist(vault: Path, port: int, python: Path) -> Dict[str, Any]:
    log = vault / ".understory" / "logs" / "dashboard.log"
    return {
        "Label": LABEL,
        "ProgramArguments": [
            str(python),
            str(vault / ".understory" / "scripts" / "study_cli.py"),
            "serve",
            "--vault", str(vault),
            "--host", HOST,
            "--port", str(port),
            "--no-open",
        ],
        "RunAtLoad": True,
        "KeepAlive": True,
        "StandardOutPath": str(log),
        "StandardErrorPath": str(log),
    }


def _plist_bytes(vault: Path, port: int, python: Path) -> bytes:
    return plistlib.dumps(build_plist(vault, port, python), fmt=plistlib.FMT_XML, sort_keys=True)


def _check_install_inputs(vault: Path, python: Path) -> None:
    if not (vault / ".understory").is_dir():
        raise LaunchdError(f"not a vault (no .understory/): {vault}")
    script = vault / ".understory" / "scripts" / "study_cli.py"
    if not script.is_file():
        raise LaunchdError(f"missing {script}; run bin/sync-vault-scripts first")
    if not (python.is_file() and os.access(python, os.X_OK)):
        raise LaunchdError(f"python is not an executable file: {python}")


def _probe(port: int, path: str, timeout: float = 2.0) -> Optional[int]:
    """HTTP status of a loopback GET, or None when nothing answers. No proxies."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://{HOST}:{port}{path}", timeout=timeout) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, OSError):
        return None


def install(vault: Path, port: int, python: Path) -> Dict[str, Any]:
    _check_install_inputs(vault, python)
    log = vault / ".understory" / "logs" / "dashboard.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    PLIST_PATH.parent.mkdir(parents=True, exist_ok=True)

    staged = PLIST_PATH.parent / f"{PLIST_PATH.name}.tmp"
    staged.write_bytes(_plist_bytes(vault, port, python))
    lint = subprocess.run(["plutil", "-lint", str(staged)], capture_output=True, text=True)
    if lint.returncode != 0:
        staged.unlink(missing_ok=True)
        raise LaunchdError(f"plutil -lint rejected the generated plist: {(lint.stdout + lint.stderr).strip()}")
    os.replace(staged, PLIST_PATH)

    # bootout fails harmlessly on a first install ("not loaded"); bootstrap is the real check.
    _launchctl("bootout", _domain(), str(PLIST_PATH))
    boot = _launchctl("bootstrap", _domain(), str(PLIST_PATH))
    if boot.returncode != 0:
        detail = (boot.stderr or boot.stdout).strip()
        raise LaunchdError(f"launchctl bootstrap {_domain()} failed (exit {boot.returncode}): {detail}")

    deadline = time.monotonic() + HTTP_WAIT_SECONDS
    code = _probe(port, "/")
    while code != 200 and time.monotonic() < deadline:
        time.sleep(0.5)
        code = _probe(port, "/")
    if code != 200:
        raise LaunchdError(f"agent loaded but http://{HOST}:{port}/ gave {code} within "
                           f"{HTTP_WAIT_SECONDS:.0f}s; see {log}")
    return {"label": LABEL, "plist": str(PLIST_PATH), "loaded": f"{_domain()}/{LABEL}",
            "url": f"http://{HOST}:{port}/", "root_http": code, "log": str(log), "python": str(python)}


def uninstall() -> Dict[str, Any]:
    plist_present = PLIST_PATH.is_file()
    if plist_present:
        stop = _launchctl("bootout", _domain(), str(PLIST_PATH))
    else:
        stop = _launchctl("bootout", f"{_domain()}/{LABEL}")
    if plist_present:
        PLIST_PATH.unlink()
    return {"label": LABEL, "was_loaded": stop.returncode == 0, "plist": str(PLIST_PATH),
            "plist_removed": plist_present}


def status(port: int) -> Dict[str, Any]:
    printed = _launchctl("print", f"{_domain()}/{LABEL}")
    loaded = printed.returncode == 0
    state = pid = None
    if loaded:
        for line in printed.stdout.splitlines():
            key, sep, value = line.strip().partition(" = ")
            if sep and key == "state" and state is None:
                state = value
            if sep and key == "pid" and pid is None:
                pid = value
    return {"label": LABEL, "plist_installed": PLIST_PATH.is_file(), "loaded": loaded,
            "state": state, "pid": pid, "url": f"http://{HOST}:{port}/",
            "root_http": _probe(port, "/"), "health_http": _probe(port, "/api/health")}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="dashboard_launchd.py",
                                     description="macOS LaunchAgent for the Study Dashboard (127.0.0.1 only).")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("install", "write the plist, bootstrap the agent, verify it answers"),
                       ("plist", "print the plist XML that install would write; writes nothing")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--vault", default=str(DEFAULT_VAULT), help="vault root (default: %(default)s)")
        p.add_argument("--port", type=int, help=f"TCP port (default: dashboard.port in vault config, else {DEFAULT_PORT})")
        p.add_argument("--python", default=str(DEFAULT_PYTHON), help="interpreter for study_cli.py (default: %(default)s)")
    p = sub.add_parser("status", help="launchd state and HTTP probes on loopback")
    p.add_argument("--vault", default=str(DEFAULT_VAULT), help="vault root (default: %(default)s)")
    p.add_argument("--port", type=int, help=f"TCP port (default: dashboard.port in vault config, else {DEFAULT_PORT})")
    sub.add_parser("uninstall", help="bootout the agent and remove the plist")
    args = parser.parse_args(argv)

    try:
        if args.command == "uninstall":
            out = uninstall()
            code = 0
        else:
            vault = Path(args.vault).expanduser().resolve()
            port = resolve_port(vault, args.port)
            if args.command == "plist":
                python = Path(os.path.abspath(os.path.expanduser(args.python)))
                sys.stdout.write(_plist_bytes(vault, port, python).decode("utf-8"))
                return 0
            if args.command == "install":
                python = Path(os.path.abspath(os.path.expanduser(args.python)))
                out = install(vault, port, python)
                code = 0
            else:
                out = status(port)
                code = 0 if out["loaded"] and out["root_http"] == 200 else 1
    except LaunchdError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    for key, value in out.items():
        print(f"{key}: {value}")
    return code


if __name__ == "__main__":
    sys.exit(main())
