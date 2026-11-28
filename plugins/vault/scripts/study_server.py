#!/usr/bin/env python3
"""study_server.py —— Loopback stdlib HTTP server for the local Study Dashboard (ADR-0045).

Binds strictly to loopback (127.0.0.1 / localhost / ::1), enforces per-process
CSRF token + Origin checks on every POST route, serves static zero-build assets
from dashboard_ui/, and serves allowlisted vault HTML applets confined strictly
inside the vault root.
"""

from __future__ import annotations

import hmac
import json
import mimetypes
import secrets
import sys
import threading
import time
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

import study_cli
import vault_config
from study import applet_store
from study import dashboard_api as api
from study import pursuit_ops

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost"})
MAX_POST_BYTES = 1_048_576  # 1 MiB
INDEX_CSP = (
    "default-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "script-src 'self' 'unsafe-inline'; "
    "font-src 'self'; "
    "img-src 'self' data:; "
    "frame-src 'self'; "
    "frame-ancestors 'self'"
)

MIME_OVERRIDES = {
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
    ".json": "application/json; charset=utf-8",
}


class DashboardHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: Tuple[str, int],
        handler_cls,
        *,
        vault: Path,
        token: str,
        ui_dir: Path,
        fixed_now_ts: Optional[int] = None,
    ) -> None:
        super().__init__(server_address, handler_cls)
        self.vault = Path(vault).resolve()
        self.token = token
        self.ui_dir = Path(ui_dir).resolve()
        self.fixed_now_ts = fixed_now_ts
        self._post_lock = threading.Lock()

    def now_ts(self) -> int:
        return int(time.time()) if self.fixed_now_ts is None else int(self.fixed_now_ts)


def _guess_mime(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in MIME_OVERRIDES:
        return MIME_OVERRIDES[ext]
    guessed, _ = mimetypes.guess_type(str(path))
    return guessed or "application/octet-stream"


def _allowed_origin(origin: str, port: int) -> bool:
    try:
        parsed = urllib.parse.urlparse(origin)
    except ValueError:
        return False
    if parsed.scheme != "http":
        return False
    if parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        return False
    return parsed.port == port


def _allowed_host(host_header: Optional[str], port: int) -> bool:
    """Reject DNS-rebinding Host headers; accept only loopback on the bound port."""
    if not host_header:
        return False
    h = host_header.strip().lower()
    allowed = {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}
    if port == 80:
        allowed.update({"127.0.0.1", "localhost", "[::1]"})
    return h in allowed


def _inject_token(html: str, token: str) -> str:
    meta = f'<meta name="dashboard-token" content="{token}">'
    if "<!--DASHBOARD_TOKEN-->" in html:
        return html.replace("<!--DASHBOARD_TOKEN-->", meta, 1)
    if "</head>" in html:
        return html.replace("</head>", f"  {meta}\n</head>", 1)
    return meta + "\n" + html


class DashboardRequestHandler(BaseHTTPRequestHandler):
    server: DashboardHTTPServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Quiet by default during tests and normal local operation
        return

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(
        self,
        status: int,
        data: bytes,
        content_type: str,
        *,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> Dict[str, Any]:
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            return {}
        try:
            length = int(raw_len)
        except ValueError:
            raise study_cli.CommandError("invalid Content-Length")
        if length < 0 or length > MAX_POST_BYTES:
            raise study_cli.CommandError("request body too large")
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise study_cli.CommandError(f"invalid JSON body: {exc}") from exc
        if not isinstance(data, dict):
            raise study_cli.CommandError("JSON body must be an object")
        return data

    def _check_host(self) -> Optional[str]:
        host_hdr = self.headers.get("Host")
        if not _allowed_host(host_hdr, self.server.server_address[1]):
            return f"disallowed Host header {host_hdr!r}"
        return None

    def _check_csrf(self) -> Optional[str]:
        sent_token = self.headers.get("X-Dashboard-Token", "")
        if not sent_token or not hmac.compare_digest(sent_token, self.server.token):
            return "missing or invalid X-Dashboard-Token"
        origin = self.headers.get("Origin")
        if origin is not None and not _allowed_origin(origin, self.server.server_address[1]):
            return f"disallowed Origin {origin!r}"
        return None

    def _serve_index(self) -> None:
        index_path = self.server.ui_dir / "index.html"
        if index_path.is_file():
            html = index_path.read_text(encoding="utf-8")
        else:
            html = "<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'><title>Study Dashboard</title></head><body><div id='app'>Dashboard UI not built yet.</div></body></html>"
        injected = _inject_token(html, self.server.token).encode("utf-8")
        self._send_bytes(
            HTTPStatus.OK,
            injected,
            "text/html; charset=utf-8",
            extra_headers={
                "Cache-Control": "no-store",
                "Content-Security-Policy": INDEX_CSP,
            },
        )

    def _serve_static(self, rel_path: str) -> None:
        clean = urllib.parse.unquote(rel_path).lstrip("/")
        if not clean or ".." in Path(clean).parts:
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found"})
            return
        ui_root = self.server.ui_dir
        target = (ui_root / clean).resolve()
        if not target.is_relative_to(ui_root) or not target.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found"})
            return
        cache = "public, max-age=86400" if clean.startswith("vendor/") else "no-cache"
        self._send_bytes(
            HTTPStatus.OK,
            target.read_bytes(),
            _guess_mime(target),
            extra_headers={"Cache-Control": cache},
        )

    def _serve_applet(self, applet_id: str) -> None:
        if not applet_id or "/" in applet_id or ".." in applet_id:
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "unknown applet"})
            return
        cfg = vault_config.load(self.server.vault)
        match = next((a for a in cfg["dashboard"]["applets"] if a["id"] == applet_id), None)
        if match is None:
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": f"unknown applet {applet_id!r}"})
            return
        raw_target = self.server.vault / match["path"]
        resolved = raw_target.resolve()
        if not resolved.is_relative_to(self.server.vault):
            self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "applet path escapes vault root"})
            return
        if resolved.suffix.lower() not in (".html", ".htm") or not resolved.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "applet file missing"})
            return
        self._send_bytes(
            HTTPStatus.OK,
            resolved.read_bytes(),
            "text/html; charset=utf-8",
            extra_headers={
                "Cache-Control": "no-store",
                "Content-Security-Policy": "frame-ancestors 'self'",
            },
        )

    def do_GET(self) -> None:
        host_err = self._check_host()
        if host_err:
            self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": host_err})
            return

        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        first = lambda k, d=None: (qs.get(k) or [d])[0]

        try:
            if path in ("/", "/index.html"):
                self._serve_index()
                return
            if path.startswith("/applets/"):
                aid = urllib.parse.unquote(path[len("/applets/"):])
                self._serve_applet(aid)
                return
            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {
                    "ok": True,
                    "status": "healthy",
                    "vault": str(self.server.vault),
                })
                return
            if path == "/api/overview":
                data = api.get_overview(self.server.vault, self.server.now_ts(), pursuit=first("pursuit"))
                self._send_json(HTTPStatus.OK, {"ok": True, **data})
                return
            if path == "/api/readiness":
                pursuit = first("pursuit")
                if not pursuit:
                    raise study_cli.CommandError("pursuit query parameter is required")
                raw_days = first("days")
                days = int(raw_days) if raw_days is not None else None
                data = api.get_readiness(self.server.vault, self.server.now_ts(), pursuit=pursuit, days=days)
                self._send_json(HTTPStatus.OK, {"ok": True, **data})
                return
            if path == "/api/telemetry":
                raw_days = first("days", "7")
                data = api.get_telemetry(self.server.vault, self.server.now_ts(), days=int(raw_days))
                self._send_json(HTTPStatus.OK, {"ok": True, **data})
                return
            if path == "/api/why":
                raw_grade = first("grade")
                data = api.get_why(
                    self.server.vault,
                    self.server.now_ts(),
                    item=first("item"),
                    grade=int(raw_grade) if raw_grade is not None else None,
                )
                self._send_json(HTTPStatus.OK, {"ok": True, **data})
                return
            if path == "/api/session":
                data = api.get_session(self.server.vault, self.server.now_ts(), session_id=first("id"))
                self._send_json(HTTPStatus.OK, {"ok": True, **data})
                return
            if path == "/api/pursuit/detail":
                rel_file = first("file")
                if not rel_file:
                    raise study_cli.CommandError("file query parameter is required")
                data = pursuit_ops.read_pursuit_detail(self.server.vault, rel_file)
                self._send_json(HTTPStatus.OK, {"ok": True, **data})
                return
            if path == "/api/applets/attempts":
                raw_limit = first("limit", "50")
                data = {"attempts": applet_store.list_attempts(
                    self.server.vault, status=first("status"), kind=first("kind"), limit=int(raw_limit))}
                self._send_json(HTTPStatus.OK, {"ok": True, **data})
                return
            if path == "/api/applets":
                data = api.get_applets(self.server.vault)
                self._send_json(HTTPStatus.OK, {"ok": True, **data})
                return
            if path.startswith("/api/"):
                self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": f"unknown endpoint {path}"})
                return
            self._serve_static(path)
        except (api.ConflictError, pursuit_ops.ConflictError) as exc:
            self._send_json(HTTPStatus.CONFLICT, {"ok": False, "error": str(exc)})
        except (study_cli.CommandError, ValueError, TypeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
        except Exception as exc:  # pragma: no cover - fail visible
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})

    def do_POST(self) -> None:
        host_err = self._check_host()
        if host_err:
            self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": host_err})
            return

        csrf_err = self._check_csrf()
        if csrf_err:
            self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": csrf_err})
            return

        path = urllib.parse.urlparse(self.path).path
        with self.server._post_lock:
            self._handle_post(path)

    def _handle_post(self, path: str) -> None:
        try:
            body = self._read_json_body()
            now_ts = self.server.now_ts()

            if path == "/api/session/start":
                raw_limit = body.get("limit")
                raw_min = body.get("minutes")
                data = api.start_session(
                    self.server.vault,
                    now_ts,
                    mode=str(body.get("mode", "auto")),
                    force=body.get("force"),
                    minutes=float(raw_min) if raw_min is not None else None,
                    deck=body.get("deck"),
                    limit=int(raw_limit) if raw_limit is not None else None,
                )
            elif path == "/api/review/answer":
                data = api.submit_review_answer(
                    self.server.vault,
                    now_ts,
                    session_id=str(body["session_id"]),
                    card_id=str(body["card_id"]),
                    rating=body["rating"],
                    latency_ms=body.get("latency_ms", 0),
                    active_ms=body.get("active_ms"),
                    rubric=str(body.get("rubric", "review")),
                )
            elif path == "/api/review/relearn":
                data = api.submit_relearn(
                    self.server.vault,
                    now_ts,
                    session_id=str(body["session_id"]),
                    card_id=str(body["card_id"]),
                    duration_ms=body.get("duration_ms", 0),
                    outcome=str(body["outcome"]),
                )
            elif path == "/api/session/finish":
                data = api.finish_session(
                    self.server.vault,
                    now_ts,
                    session_id=str(body["session_id"]),
                    end=body.get("end"),
                )
            elif path == "/api/grade/override":
                data = api.override_grade(
                    self.server.vault,
                    now_ts,
                    grade_id=int(body["grade_id"]),
                    rating=body["rating"],
                    note=str(body.get("note", "")),
                )
            elif path == "/api/weights/confirm":
                data = api.confirm_weights(self.server.vault, now_ts)
            elif path == "/api/sync":
                data = api.run_sync(self.server.vault, now_ts)
            elif path == "/api/applets/attempts":
                applet_id = str(body.get("applet", ""))
                cfg = vault_config.load(self.server.vault)
                if not any(a["id"] == applet_id for a in cfg["dashboard"]["applets"]):
                    raise study_cli.CommandError(f"unknown applet {applet_id!r}")
                data = applet_store.ingest(self.server.vault, body["payload"], applet=applet_id, source="applet")
            elif path == "/api/pursuit/milestone/settle":
                data = pursuit_ops.settle_milestone(
                    self.server.vault,
                    str(body["file"]),
                    int(body["index"]),
                    done=bool(body.get("done", True)),
                    expected_sha=body.get("expected_sha"),
                )
            elif path == "/api/pursuit/milestone/note":
                data = pursuit_ops.note_milestone(
                    self.server.vault,
                    str(body["file"]),
                    int(body["index"]),
                    str(body.get("note", "")),
                    expected_sha=body.get("expected_sha"),
                )
            elif path == "/api/pursuit/milestone/delete":
                data = pursuit_ops.delete_milestone(
                    self.server.vault,
                    str(body["file"]),
                    int(body["index"]),
                    expected_sha=body.get("expected_sha"),
                )
            elif path == "/api/pursuit/milestone/add":
                data = pursuit_ops.add_milestone(
                    self.server.vault,
                    str(body["file"]),
                    str(body["date"]),
                    str(body["event"]),
                    note=str(body.get("note", "")),
                    expected_sha=body.get("expected_sha"),
                )
            elif path == "/api/pursuit/task/toggle":
                data = pursuit_ops.toggle_task(
                    self.server.vault,
                    str(body["file"]),
                    int(body["line_no"]),
                    done=body.get("done"),
                    expected_sha=body.get("expected_sha"),
                )
            elif path == "/api/pursuit/task/add":
                data = pursuit_ops.add_task(
                    self.server.vault,
                    str(body["file"]),
                    str(body["text"]),
                    expected_sha=body.get("expected_sha"),
                )
            elif path == "/api/pomodoro/event":
                data = api.emit_pomodoro_event(
                    self.server.vault,
                    now_ts,
                    kind=str(body["kind"]),
                    timer_id=str(body["timer_id"]),
                    pursuit=body.get("pursuit"),
                    planned_minutes=body.get("planned_minutes"),
                )
            else:
                self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": f"unknown endpoint {path}"})
                return

            self._send_json(HTTPStatus.OK, {"ok": True, **data})
        except (api.ConflictError, pursuit_ops.ConflictError) as exc:
            self._send_json(HTTPStatus.CONFLICT, {"ok": False, "error": str(exc)})
        except KeyError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"missing required field {exc}"})
        except (study_cli.CommandError, ValueError, TypeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
        except Exception as exc:  # pragma: no cover - fail visible
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})


def create_server(
    vault: Path,
    *,
    host: str = "127.0.0.1",
    port: Optional[int] = None,
    now_ts: Optional[int] = None,
    ui_dir: Optional[Path] = None,
) -> Tuple[DashboardHTTPServer, str]:
    if host not in LOOPBACK_HOSTS:
        raise ValueError(f"dashboard server binds to loopback only; refused host {host!r}")
    vault_path = Path(vault).expanduser().resolve()
    cfg = vault_config.load(vault_path)
    bind_port = int(cfg["dashboard"]["port"]) if port is None else int(port)
    token = secrets.token_urlsafe(24)
    assets_dir = Path(ui_dir).resolve() if ui_dir is not None else (CURRENT_DIR / "dashboard_ui")
    server = DashboardHTTPServer(
        (host, bind_port),
        DashboardRequestHandler,
        vault=vault_path,
        token=token,
        ui_dir=assets_dir,
        fixed_now_ts=now_ts,
    )
    return server, token
