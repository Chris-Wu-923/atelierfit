"""AtelierFit client for the Clothsy AI Virtual Try-On API v1 (zero third-party dependencies).

API reference: https://clothsyai.fabricvton.com/docs/api/
  - Base URL: https://api.clothsyai.fabricvton.com/api/v1
  - Auth header: Authorization: Bearer <developer key>
  - GET  /account       -> { "credits": number }
  - POST /images        -> multipart/form-data field "file" (JPEG/PNG <= 4 MB)
                           -> { "id": "img_...", "expiresAt": "..." }
  - POST /tryons        -> JSON { personImageId|personImageUrl,
                                    garmentImageId|garmentImageUrl,
                                    consent: true, title?: str (<=120) }
                           + Header Idempotency-Key (8-128 [A-Za-z0-9_-])
                           -> 202 { "id": "...", "status": "pending", "pollUrl": "..." }
  - POST /tryons/sync   -> Same JSON + Idempotency-Key; waits up to ~55s server-side
  - GET  /tryons/{id}   -> { "id": "...", "status": "pending"|"success"|"failed",
                             "resultUrl": str|null, "message"?: str }
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Tuple

DEFAULT_BASE_URL = "https://api.clothsyai.fabricvton.com/api/v1"
MAX_IMAGE_BYTES = 4 * 1024 * 1024
RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})
IDEMPOTENCY_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{8,128}$")
TRYON_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
MAX_RETRY_AFTER_SECONDS = 30

FRIENDLY_MESSAGES: Dict[str, str] = {
    "INVALID_API_KEY": "The Clothsy API key was rejected. Verify your developer key in Settings.",
    "INSUFFICIENT_CREDITS": "Your Clothsy account has 0 credits remaining.",
    "PERSON_PHOTO_REJECTED": "We could not use that person photo. Upload a clear, well-lit, front-facing adult portrait.",
    "IMAGE_REJECTED": "The uploaded image could not be processed. Try another clear JPEG or PNG photo.",
    "IMAGE_TOO_LARGE": "Image exceeds Clothsy's 4 MB file limit. Resize and try again.",
    "UNSUPPORTED_IMAGE": "Only JPEG and PNG images are supported by Clothsy AI.",
    "INVALID_IMAGE_ID": "Uploaded image reference expired or could not be read. Re-upload the image.",
    "IMAGE_DOWNLOAD_FAILED": "Clothsy could not download the remote HTTPS image URL.",
    "CONSENT_REQUIRED": "Explicit 18+ shopper consent is required before running a virtual try-on.",
    "RATE_LIMITED": "Clothsy API rate limit reached. Wait a moment and retry.",
    "TRYON_FAILED": "The try-on did not complete. Failed try-ons are refunded automatically by Clothsy.",
    "TRYON_TIMEOUT": "The try-on is taking longer than expected. Keep polling or retry shortly.",
}


class ClothsyAPIError(Exception):
    """Structured error raised for Clothsy API failures."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "API_ERROR",
        status: Optional[int] = None,
        retry_after: Optional[int] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status = status
        self.retry_after = retry_after

    @property
    def friendly_message(self) -> str:
        return FRIENDLY_MESSAGES.get(self.code, "Clothsy request failed. Check the input and try again.")


def mask_api_key(api_key: Optional[str]) -> str:
    """Safely mask an API key for UI/log display without exposing secret material."""
    if not api_key or not isinstance(api_key, str):
        return ""
    return "********"


def sniff_image_content_type(image_bytes: bytes) -> Optional[str]:
    """Detect JPEG or PNG from magic bytes."""
    if len(image_bytes) >= 3 and image_bytes[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if len(image_bytes) >= 8 and image_bytes[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    return None


def validate_image_bytes(image_bytes: bytes, declared_type: Optional[str] = None) -> str:
    """Validate image size (<= 4 MB) and format (JPEG/PNG), returning canonical MIME type."""
    if not image_bytes:
        raise ClothsyAPIError("Image payload is empty.", code="INVALID_REQUEST", status=400)
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ClothsyAPIError(
            "Image exceeds the 4 MB Clothsy limit.",
            code="IMAGE_TOO_LARGE",
            status=413,
        )
    detected = sniff_image_content_type(image_bytes)
    content_type = detected if declared_type in (None, detected) else None
    if content_type not in ("image/jpeg", "image/png"):
        raise ClothsyAPIError(
            "Only JPEG and PNG images are supported.",
            code="UNSUPPORTED_IMAGE",
            status=415,
        )
    return content_type


def _validate_image_source(field_prefix: str, source: Dict[str, Any]) -> Dict[str, str]:
    """Convert `{url}` or `{imageId}` into Clothsy wire key `<prefix>ImageUrl` or `<prefix>ImageId`."""
    if not isinstance(source, dict):
        raise ClothsyAPIError(
            f"`{field_prefix}` must be a dict containing either `url` or `imageId`.",
            code="INVALID_REQUEST",
            status=400,
        )
    has_url = source.get("url") is not None
    has_id = source.get("imageId") is not None
    if has_url == has_id:
        raise ClothsyAPIError(
            f"`{field_prefix}` must provide exactly one of `url` or `imageId`.",
            code="INVALID_REQUEST",
            status=400,
        )
    if has_url:
        url = str(source["url"]).strip()
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ClothsyAPIError(
                f"`{field_prefix}.url` must be a valid public https:// URL.",
                code="INVALID_REQUEST",
                status=400,
            )
        return {f"{field_prefix}ImageUrl": url}

    image_id = str(source["imageId"]).strip()
    if not image_id:
        raise ClothsyAPIError(
            f"`{field_prefix}.imageId` must be a non-empty image id from POST /images.",
            code="INVALID_REQUEST",
            status=400,
        )
    return {f"{field_prefix}ImageId": image_id}


def build_tryon_payload(
    *,
    person: Dict[str, Any],
    garment: Dict[str, Any],
    consent: bool,
    title: Optional[str] = None,
    idempotency_key: Optional[str] = None,
) -> Tuple[Dict[str, Any], str]:
    """Build and validate the exact Clothsy v1 JSON payload + Idempotency-Key header."""
    if consent is not True:
        raise ClothsyAPIError(
            "Explicit user consent (`consent=True`) is required before try-on processing.",
            code="CONSENT_REQUIRED",
            status=400,
        )
    body: Dict[str, Any] = {}
    body.update(_validate_image_source("person", person))
    body.update(_validate_image_source("garment", garment))
    body["consent"] = True

    if title is not None:
        cleaned_title = str(title).strip()
        if len(cleaned_title) > 120:
            raise ClothsyAPIError(
                "`title` must be at most 120 characters.",
                code="INVALID_REQUEST",
                status=400,
            )
        if cleaned_title:
            body["title"] = cleaned_title

    key = idempotency_key if idempotency_key is not None else uuid.uuid4().hex
    if not isinstance(key, str) or not IDEMPOTENCY_KEY_RE.match(key):
        raise ClothsyAPIError(
            "`idempotency_key` must be 8-128 characters of [A-Za-z0-9_-].",
            code="INVALID_REQUEST",
            status=400,
        )
    return body, key


def encode_multipart_image(
    image_bytes: bytes,
    filename: str,
    content_type: str,
    boundary: Optional[str] = None,
) -> Tuple[bytes, str]:
    """Encode a `file` multipart/form-data body for Clothsy POST /images."""
    safe_boundary = boundary or f"----AtelierFitBoundary{uuid.uuid4().hex}"
    safe_name = re.sub(r'[^A-Za-z0-9._-]', "_", filename) or "photo.jpg"
    parts = [
        f"--{safe_boundary}\r\n".encode("ascii"),
        (
            f'Content-Disposition: form-data; name="file"; filename="{safe_name}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode("utf-8"),
        image_bytes,
        f"\r\n--{safe_boundary}--\r\n".encode("ascii"),
    ]
    return b"".join(parts), f"multipart/form-data; boundary={safe_boundary}"


def _code_for_status(status: int) -> str:
    mapping = {
        401: "INVALID_API_KEY",
        402: "INSUFFICIENT_CREDITS",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        413: "IMAGE_TOO_LARGE",
        429: "RATE_LIMITED",
        502: "START_FAILED",
        503: "UNAVAILABLE",
    }
    if status in mapping:
        return mapping[status]
    return "INTERNAL_ERROR" if status >= 500 else "BAD_REQUEST"


def _parse_retry_after(header_value: Optional[str]) -> Optional[int]:
    if not header_value:
        return None
    try:
        secs = int(float(header_value.strip()))
        return max(0, secs)
    except ValueError:
        return None


@dataclass
class HttpResponse:
    status: int
    body: bytes
    headers: Dict[str, str]


TransportFn = Callable[[str, str, Dict[str, str], Optional[bytes], float], HttpResponse]


def _default_urllib_transport(
    method: str,
    url: str,
    headers: Dict[str, str],
    body: Optional[bytes],
    timeout: float,
) -> HttpResponse:
    req = urllib.request.Request(url=url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return HttpResponse(status=resp.status, body=resp.read(), headers=resp_headers)
    except urllib.error.HTTPError as exc:
        resp_headers = {k.lower(): v for k, v in (exc.headers.items() if exc.headers else [])}
        return HttpResponse(status=exc.code, body=exc.read(), headers=resp_headers)
    except urllib.error.URLError as exc:
        raise ClothsyAPIError(
            f"Could not reach Clothsy AI API: {exc.reason}",
            code="CONNECTION_ERROR",
        ) from exc
    except TimeoutError as exc:
        raise ClothsyAPIError(
            f"Clothsy AI API request timed out after {timeout:.0f}s.",
            code="CONNECTION_ERROR",
        ) from exc


class ClothsyClient:
    """Server-side Clothsy AI v1 API client with idempotency and retry handling."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout_seconds: float = 60.0,
        max_retries: int = 2,
        retry_delay_seconds: float = 1.0,
        transport: Optional[TransportFn] = None,
    ) -> None:
        cleaned = (api_key or "").strip()
        if not cleaned:
            raise ClothsyAPIError(
                "Missing Clothsy AI API key (CLOTHSY_API_KEY).",
                code="MISSING_API_KEY",
                status=401,
            )
        self._api_key = cleaned
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max(0, int(max_retries))
        self.retry_delay_seconds = max(0.0, float(retry_delay_seconds))
        self._transport: TransportFn = transport or _default_urllib_transport

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        headers: Optional[Dict[str, str]] = None,
        body: Optional[bytes] = None,
        timeout: Optional[float] = None,
        allow_retry: bool = True,
    ) -> Tuple[int, Dict[str, Any]]:
        url = f"{self.base_url}{path}"
        req_headers = {
            "Accept": "application/json",
            "User-Agent": "AtelierFit/1.0 (+HackTheFashion2026)",
            **(headers or {}),
            "Authorization": f"Bearer {self._api_key}",
        }
        effective_timeout = timeout if timeout is not None else self.timeout_seconds
        retries = self.max_retries if allow_retry else 0

        for attempt in range(retries + 1):
            try:
                resp = self._transport(method, url, req_headers, body, effective_timeout)
            except ClothsyAPIError:
                if attempt >= retries:
                    raise
                time.sleep(self.retry_delay_seconds * (2 ** attempt))
                continue

            parsed: Optional[Dict[str, Any]] = None
            if resp.body:
                try:
                    raw_obj = json.loads(resp.body.decode("utf-8"))
                    if isinstance(raw_obj, dict):
                        parsed = raw_obj
                except (UnicodeDecodeError, json.JSONDecodeError):
                    parsed = None

            if 200 <= resp.status < 300:
                if parsed is None:
                    raise ClothsyAPIError(
                        "Clothsy AI API returned an unreadable JSON payload.",
                        code="INVALID_RESPONSE",
                        status=502,
                    )
                return resp.status, parsed

            retry_after = _parse_retry_after(resp.headers.get("retry-after"))
            err_code = (
                str(parsed["code"])
                if parsed and isinstance(parsed.get("code"), str) and parsed["code"]
                else _code_for_status(resp.status)
            )
            err_msg = (
                str(parsed["error"])
                if parsed and isinstance(parsed.get("error"), str) and parsed["error"]
                else f"Clothsy API request failed with HTTP {resp.status}."
            )
            error = ClothsyAPIError(
                err_msg,
                code=err_code,
                status=resp.status,
                retry_after=retry_after,
            )
            if attempt >= retries or resp.status not in RETRYABLE_STATUS:
                raise error

            wait_s = (
                min(retry_after, MAX_RETRY_AFTER_SECONDS)
                if resp.status == 429 and retry_after is not None
                else self.retry_delay_seconds * (2 ** attempt)
            )
            if wait_s > 0:
                time.sleep(wait_s)

        raise ClothsyAPIError("Request exhausted retries.", code="CONNECTION_ERROR")

    def get_account_credits(self) -> Dict[str, Any]:
        """Call GET /account to validate key and read remaining credits."""
        _, data = self._request_json("GET", "/account", allow_retry=False)
        credits = data.get("credits")
        if type(credits) not in (int, float) or credits < 0:
            raise ClothsyAPIError("Missing credits.", code="INVALID_RESPONSE", status=502)
        return {
            "credits": int(credits),
            "raw": data,
        }

    def upload_image(
        self,
        image_bytes: bytes,
        *,
        filename: Optional[str] = None,
        content_type: Optional[str] = None,
    ) -> Dict[str, str]:
        """Call POST /images (free, 24h imageId) with JPEG/PNG <= 4 MB."""
        mime = validate_image_bytes(image_bytes, declared_type=content_type)
        ext = "png" if mime == "image/png" else "jpg"
        upload_name = filename or f"atelierfit_upload.{ext}"
        body, multipart_ct = encode_multipart_image(image_bytes, upload_name, mime)
        _, data = self._request_json(
            "POST",
            "/images",
            headers={"Content-Type": multipart_ct},
            body=body,
        )
        return {
            "id": str(data.get("id", "")),
            "expiresAt": str(data.get("expiresAt", "")),
        }

    def create_tryon(
        self,
        *,
        person: Dict[str, Any],
        garment: Dict[str, Any],
        consent: bool,
        title: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        sync: bool = False,
    ) -> Dict[str, Any]:
        """Start a virtual try-on via POST /tryons or POST /tryons/sync."""
        payload, key = build_tryon_payload(
            person=person,
            garment=garment,
            consent=consent,
            title=title,
            idempotency_key=idempotency_key,
        )
        path = "/tryons/sync" if sync else "/tryons"
        timeout = max(self.timeout_seconds, 90.0) if sync else self.timeout_seconds
        status, data = self._request_json(
            "POST",
            path,
            headers={
                "Content-Type": "application/json",
                "Idempotency-Key": key,
            },
            body=json.dumps(payload).encode("utf-8"),
            timeout=timeout,
        )
        normalized_status = data.get("status")
        if status == 202 and normalized_status not in ("success", "failed"):
            normalized_status = "pending"
        elif normalized_status not in ("pending", "success", "failed"):
            normalized_status = "pending"

        tryon_id = str(data.get("id", ""))
        result: Dict[str, Any] = {
            "id": tryon_id,
            "status": normalized_status,
            "resultUrl": data.get("resultUrl") if isinstance(data.get("resultUrl"), str) else None,
            "pollUrl": str(data.get("pollUrl") or f"/api/v1/tryons/{tryon_id}"),
            "idempotencyKey": key,
        }
        if isinstance(data.get("message"), str):
            result["message"] = data["message"]
        return result

    def get_tryon(self, tryon_id: str) -> Dict[str, Any]:
        """Poll try-on status via GET /tryons/{id}."""
        cleaned = (tryon_id or "").strip()
        if not cleaned or not TRYON_ID_RE.match(cleaned):
            raise ClothsyAPIError("Invalid try-on id.", code="INVALID_REQUEST", status=400)
        _, data = self._request_json(
            "GET",
            f"/tryons/{urllib.parse.quote(cleaned, safe='')}",
            allow_retry=False,
        )
        status = data.get("status")
        if status not in ("pending", "success", "failed"):
            status = "pending"
        out: Dict[str, Any] = {
            "id": str(data.get("id", cleaned)),
            "status": status,
            "resultUrl": data.get("resultUrl") if isinstance(data.get("resultUrl"), str) else None,
        }
        if isinstance(data.get("message"), str):
            out["message"] = data["message"]
        return out
