#!/usr/bin/env python3
"""AtelierFit local web application & secure Clothsy AI v1 proxy server.

Zero third-party dependencies (Python 3.12 standard library only).
Keeps CLOTHSY_API_KEY strictly server-side while serving the static web studio,
deterministic fit-risk engine, capsule/ROI analytics, and Clothsy API proxy routes.
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import re
import threading
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from atelierfit.catalog import get_catalog, get_wardrobe_base
from atelierfit.clothsy_client import (
    DEFAULT_BASE_URL,
    MAX_IMAGE_BYTES,
    ClothsyAPIError,
    ClothsyClient,
    mask_api_key,
)
from atelierfit.fit_engine import analyze_fit
from atelierfit.impact_engine import calculate_return_impact, evaluate_capsule_compatibility

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
MAX_JSON_BODY_BYTES = 14 * 1024 * 1024  # Accommodates two base64-encoded <=4MB images
DATA_URL_RE = re.compile(r"^data:(image/(?:jpeg|jpg|png));base64,(.+)$", re.S | re.I)


def load_dotenv(env_path: Path) -> None:
    """Load simple KEY=VALUE pairs from a local .env file if present."""
    if not env_path.is_file():
        return
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except OSError:
        return


def decode_base64_image(raw_value: str) -> Tuple[bytes, Optional[str]]:
    """Decode a data:image/...;base64,... string or raw base64 string into bytes + MIME."""
    cleaned = (raw_value or "").strip()
    if not cleaned:
        raise ClothsyAPIError("Empty image payload.", code="INVALID_REQUEST", status=400)
    declared_mime: Optional[str] = None
    match = DATA_URL_RE.match(cleaned)
    if match:
        mime = match.group(1).lower()
        declared_mime = "image/jpeg" if mime == "image/jpg" else mime
        b64_part = match.group(2)
    else:
        b64_part = cleaned
    try:
        decoded = base64.b64decode(b64_part, validate=True)
    except Exception as exc:
        raise ClothsyAPIError("Invalid base64 image encoding.", code="INVALID_REQUEST", status=400) from exc
    if len(decoded) > MAX_IMAGE_BYTES:
        raise ClothsyAPIError(
            "Image exceeds Clothsy's 4 MB upload limit.",
            code="IMAGE_TOO_LARGE",
            status=413,
        )
    return decoded, declared_mime


class AppState:
    """Thread-safe server-side runtime state holding optional Clothsy credentials."""

    def __init__(
        self,
        *,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        client_factory: Optional[Any] = None,
    ) -> None:
        self._lock = threading.Lock()
        self._api_key = (api_key or "").strip()
        self._base_url = (base_url or DEFAULT_BASE_URL).strip().rstrip("/")
        self._credits: Optional[int] = None
        self._client_factory = client_factory or ClothsyClient

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            has_key = bool(self._api_key)
            return {
                "mode": "live" if has_key else "demo",
                "has_api_key": has_key,
                "masked_key": mask_api_key(self._api_key) if has_key else "",
                "base_url": self._base_url,
                "credits": self._credits,
            }

    def set_credentials(
        self,
        api_key: str,
        *,
        base_url: Optional[str] = None,
        verify: bool = True,
    ) -> Dict[str, Any]:
        cleaned_key = (api_key or "").strip()
        target_base = (base_url or self._base_url or DEFAULT_BASE_URL).strip().rstrip("/")
        if not cleaned_key:
            with self._lock:
                self._api_key = ""
                self._base_url = target_base
                self._credits = None
            return self.snapshot()

        verified_credits: Optional[int] = None
        if verify:
            temp_client = self._client_factory(cleaned_key, base_url=target_base)
            acct = temp_client.get_account_credits()
            verified_credits = acct["credits"]

        with self._lock:
            self._api_key = cleaned_key
            self._base_url = target_base
            self._credits = verified_credits
        return self.snapshot()

    def update_credits(self, credits: Optional[int]) -> None:
        with self._lock:
            self._credits = credits

    def get_client(self) -> ClothsyClient:
        with self._lock:
            key = self._api_key
            base = self._base_url
        if not key:
            raise ClothsyAPIError(
                "No Clothsy API key configured on the local server. Add your developer key in Settings.",
                code="MISSING_API_KEY",
                status=401,
            )
        return self._client_factory(key, base_url=base)


def create_handler_class(state: AppState, static_dir: Path = STATIC_DIR) -> type[BaseHTTPRequestHandler]:
    """Bind an AppState instance to an HTTP request handler class."""

    class AtelierFitHandler(BaseHTTPRequestHandler):
        server_version = "AtelierFit/1.0"

        def log_message(self, format: str, *args: Any) -> None:
            # Keep server stdout concise; never log request bodies or secrets.
            if os.environ.get("ATELIERFIT_QUIET") == "1":
                return
            super().log_message(format, *args)

        def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)

        def _read_json_body(self) -> Dict[str, Any]:
            length_str = self.headers.get("Content-Length", "0")
            try:
                length = int(length_str)
            except ValueError as exc:
                raise ValueError("Invalid Content-Length header.") from exc
            if length < 0 or length > MAX_JSON_BODY_BYTES:
                raise ValueError("Request body exceeds maximum allowed size.")
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("Request body must be valid JSON.") from exc
            if not isinstance(parsed, dict):
                raise ValueError("JSON root must be an object.")
            return parsed

        def _serve_static(self, req_path: str) -> None:
            clean = req_path.split("?", 1)[0]
            rel = "index.html" if clean in ("", "/") else clean.lstrip("/")
            candidate = (static_dir / rel).resolve()
            static_root = static_dir.resolve()
            if not candidate.is_relative_to(static_root) or not candidate.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Asset not found.", "code": "NOT_FOUND"})
                return
            mime, _ = mimetypes.guess_type(str(candidate))
            content_type = mime or "application/octet-stream"
            if content_type.startswith("text/") or content_type in ("application/javascript", "application/json"):
                content_type = f"{content_type}; charset=utf-8"
            data = candidate.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {"status": "ok", "service": "atelierfit"})
                return

            if path == "/api/config":
                info = state.snapshot()
                info["catalog"] = get_catalog()
                info["wardrobe_base"] = get_wardrobe_base()
                self._send_json(HTTPStatus.OK, info)
                return

            if path == "/api/clothsy/account":
                try:
                    client = state.get_client()
                    acct = client.get_account_credits()
                    state.update_credits(acct["credits"])
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "mode": "live",
                            "credits": acct["credits"],
                            "masked_key": state.snapshot()["masked_key"],
                        },
                    )
                except ClothsyAPIError as exc:
                    self._send_json(
                        exc.status or HTTPStatus.BAD_GATEWAY,
                        {"error": exc.friendly_message, "code": exc.code},
                    )
                return

            if path.startswith("/api/clothsy/tryon/"):
                tryon_id = urllib.parse.unquote(path[len("/api/clothsy/tryon/") :]).strip("/")
                try:
                    client = state.get_client()
                    result = client.get_tryon(tryon_id)
                    self._send_json(HTTPStatus.OK, result)
                except ClothsyAPIError as exc:
                    self._send_json(
                        exc.status or HTTPStatus.BAD_GATEWAY,
                        {"error": exc.friendly_message, "code": exc.code},
                    )
                return

            self._serve_static(path)

        def do_POST(self) -> None:
            origin = self.headers.get("Origin")
            if origin and origin != "http://" + self.headers.get("Host", ""):
                self._send_json(403, {"error": "Local requests only."})
                return
            if self.headers.get_content_type() != "application/json":
                self._send_json(415, {"error": "Expected JSON."})
                return
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            try:
                body = self._read_json_body()
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc), "code": "INVALID_REQUEST"})
                return

            if path == "/api/config/key":
                api_key = str(body.get("apiKey", ""))
                if not isinstance(body.get("apiKey"), str) or any(c.isspace() for c in api_key.strip()):
                    self._send_json(400, {"error": "Invalid key format."})
                    return
                try:
                    snap = state.set_credentials(
                        api_key,
                        verify=True,
                    )
                    self._send_json(HTTPStatus.OK, {"ok": True, **snap})
                except ClothsyAPIError as exc:
                    self._send_json(
                        exc.status or HTTPStatus.BAD_GATEWAY,
                        {"ok": False, "error": exc.friendly_message, "code": exc.code},
                    )
                return

            if path == "/api/fit-analyze":
                try:
                    result = analyze_fit(
                        height_cm=body.get("height_cm", 174),
                        chest_cm=body.get("chest_cm", 96),
                        shoulder_cm=body.get("shoulder_cm", 44),
                        waist_cm=body.get("waist_cm", 80),
                        garment_id=body.get("garment_id"),
                        silhouette_override=body.get("silhouette"),
                        stretch_override=body.get("stretch_pct"),
                        fit_preference=str(body.get("fit_preference", "Balanced")),
                        tryon_completed=bool(body.get("tryon_completed", False)),
                    )
                    self._send_json(HTTPStatus.OK, result)
                except (ValueError, TypeError) as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc), "code": "VALIDATION_ERROR"})
                return

            if path == "/api/capsule-analyze":
                try:
                    result = evaluate_capsule_compatibility(
                        garment_id=str(body.get("garment_id", "")),
                        selected_wardrobe_ids=body.get("selected_wardrobe_ids"),
                        projected_wears_per_year=int(body.get("projected_wears_per_year", 36)),
                    )
                    self._send_json(HTTPStatus.OK, result)
                except (ValueError, TypeError) as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc), "code": "VALIDATION_ERROR"})
                return

            if path == "/api/impact-calculate":
                try:
                    result = calculate_return_impact(
                        monthly_orders=int(body.get("monthly_orders", 4500)),
                        avg_order_value_usd=float(body.get("avg_order_value_usd", 215)),
                        baseline_return_rate_pct=float(body.get("baseline_return_rate_pct", 32.0)),
                        processing_cost_per_return_usd=float(body.get("processing_cost_per_return_usd", 18.5)),
                        tryon_adoption_pct=float(body.get("tryon_adoption_pct", 48.0)),
                        fit_return_reduction_pct=float(body.get("fit_return_reduction_pct", 35.0)),
                    )
                    self._send_json(HTTPStatus.OK, result)
                except (ValueError, TypeError) as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc), "code": "VALIDATION_ERROR"})
                return

            if path == "/api/clothsy/tryon":
                try:
                    if body.get("consent") is not True:
                        raise ClothsyAPIError(
                            "Explicit 18+ shopper consent is required before calling Clothsy AI.",
                            code="CONSENT_REQUIRED",
                            status=400,
                        )
                    client = state.get_client()

                    # Resolve person source (upload local photo bytes -> imageId OR pass https URL)
                    if body.get("personImageBase64"):
                        p_bytes, p_mime = decode_base64_image(str(body["personImageBase64"]))
                        uploaded_p = client.upload_image(p_bytes, filename=None, content_type=p_mime)
                        person_source: Dict[str, Any] = {"imageId": uploaded_p["id"]}
                    elif body.get("personImageUrl"):
                        person_source = {"url": str(body["personImageUrl"])}
                    else:
                        raise ClothsyAPIError(
                            "Provide either `personImageBase64` or `personImageUrl`.",
                            code="INVALID_REQUEST",
                            status=400,
                        )

                    # Resolve garment source (upload local garment bytes -> imageId OR pass https URL)
                    if body.get("garmentImageBase64"):
                        g_bytes, g_mime = decode_base64_image(str(body["garmentImageBase64"]))
                        uploaded_g = client.upload_image(g_bytes, filename=None, content_type=g_mime)
                        garment_source: Dict[str, Any] = {"imageId": uploaded_g["id"]}
                    elif body.get("garmentImageUrl"):
                        garment_source = {"url": str(body["garmentImageUrl"])}
                    else:
                        raise ClothsyAPIError(
                            "Provide either `garmentImageBase64` or `garmentImageUrl`.",
                            code="INVALID_REQUEST",
                            status=400,
                        )

                    sync_mode = str(body.get("mode", "async")).lower() == "sync"
                    created = client.create_tryon(
                        person=person_source,
                        garment=garment_source,
                        consent=True,
                        title=str(body.get("title", "")).strip()[:120] or None,
                        idempotency_key=body.get("idempotencyKey"),
                        sync=sync_mode,
                    )
                    status_code = HTTPStatus.OK if created.get("status") == "success" else HTTPStatus.ACCEPTED
                    self._send_json(
                        status_code,
                        {
                            "id": created["id"],
                            "status": created["status"],
                            "resultUrl": created.get("resultUrl"),
                            "pollEndpoint": f"/api/clothsy/tryon/{created['id']}",
                            "idempotencyKey": created.get("idempotencyKey"),
                            "aiLabel": "AI-generated virtual try-on preview powered by Clothsy AI",
                        },
                    )
                except ClothsyAPIError as exc:
                    self._send_json(
                        exc.status or HTTPStatus.BAD_GATEWAY,
                        {"error": exc.friendly_message, "code": exc.code},
                    )
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found.", "code": "NOT_FOUND"})

    return AtelierFitHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    state: Optional[AppState] = None,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer instance."""
    runtime_state = state or AppState(
        api_key=os.environ.get("CLOTHSY_API_KEY", ""),
        base_url=os.environ.get("CLOTHSY_API_BASE_URL", DEFAULT_BASE_URL),
    )
    handler_cls = create_handler_class(runtime_state)
    return ThreadingHTTPServer((host, port), handler_cls)


def main() -> None:
    load_dotenv(BASE_DIR / ".env")
    parser = argparse.ArgumentParser(description="Run the AtelierFit local web app and Clothsy AI proxy.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765)")
    args = parser.parse_args()

    httpd = create_server(host=args.host, port=args.port)
    mode = "LIVE (CLOTHSY_API_KEY detected)" if os.environ.get("CLOTHSY_API_KEY") else "DEMO (paste key in UI Settings for Live Mode)"
    print(f"AtelierFit running at http://{args.host}:{args.port}/  [Mode: {mode}]", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down AtelierFit server.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
