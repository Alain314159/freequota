#!/usr/bin/env python3
"""Fetch condicional (ETag/Last-Modified) con evidencia completa.

Señal barata del embudo: 304 = saltar parseo. Nunca única señal:
sin validadores o con validadores sospechosos se descarga igual y el
barrido completo periódico es la red de seguridad. Guarda status,
URL final tras redirect, validadores y hash del HTML crudo.
Reutiliza la validación SSRF de check.py en solo lectura (importar
no toca producción); si no está disponible, validación mínima propia.
"""
import hashlib
import ipaddress
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    from check import validate_url as _validate_url  # noqa: E402
except Exception:  # pragma: no cover - check.py está en el repo
    def _validate_url(url):
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or not u.hostname or u.username:
            return "non-https or userinfo URL"
        try:
            infos = socket.getaddrinfo(u.hostname, 443,
                                       proto=socket.IPPROTO_TCP)
            if not all(ipaddress.ip_address(i[4][0]).is_global
                       for i in infos):
                return "host not public"
        except Exception:
            return "dns failed"
        return None

UA = {"User-Agent": "FreeQuota-Observatorio/0.1 "
                    "(+https://github.com/Alain314159/freequota)",
      "Accept-Language": "en-US,en;q=0.9",
      "Accept-Encoding": "gzip"}
MAX_READ = 4_000_000


class _Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        reason = _validate_url(newurl)
        if reason:
            raise urllib.error.URLError(f"unsafe redirect: {reason}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_Redirect)


def _decode(raw, headers):
    encoding = (headers.get("Content-Encoding") or "").lower()
    if "gzip" in encoding or raw[:2] == b"\x1f\x8b":
        raw = zlib.decompressobj(31).decompress(raw, MAX_READ)
    elif "deflate" in encoding:
        try:
            raw = zlib.decompressobj().decompress(raw, MAX_READ)
        except zlib.error:
            raw = zlib.decompressobj(-zlib.MAX_WBITS).decompress(raw, MAX_READ)
    charset = headers.get_content_charset() or "utf-8" \
        if hasattr(headers, "get_content_charset") else "utf-8"
    return raw.decode(charset, "ignore")


def fetch(url, validators=None, timeout=20, retries=1):
    """GET condicional. Devuelve evidencia siempre, también en fallo.

    validators: {"etag":..., "last_modified":...} de la corrida
    anterior. 304 -> not_modified=True sin cuerpo. 403/429/challenge
    se marca blocked y se retrocede: no evadir a cualquier precio.
    """
    started = time.monotonic()
    evidence = {"url": url, "final_url": None, "status": None,
                "etag": None, "last_modified": None, "html": None,
                "html_hash": None, "html_bytes": 0,
                "not_modified": False, "blocked": False, "error": None,
                "conditional_sent": bool(validators and (
                    validators.get("etag") or validators.get("last_modified")))}
    reason = _validate_url(url)
    if reason:
        evidence["error"] = f"invalid url: {reason}"
        return evidence
    headers = dict(UA)
    if validators:
        if validators.get("etag"):
            headers["If-None-Match"] = validators["etag"]
        if validators.get("last_modified"):
            headers["If-Modified-Since"] = validators["last_modified"]
    last_error = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with _OPENER.open(req, timeout=timeout) as resp:
                raw = resp.read(MAX_READ)
                evidence.update(
                    status=resp.status, final_url=resp.geturl(),
                    etag=resp.headers.get("ETag"),
                    last_modified=resp.headers.get("Last-Modified"),
                    html_bytes=len(raw),
                    html_hash=hashlib.sha256(raw).hexdigest())
                evidence["html"] = _decode(raw, resp.headers)
            break
        except urllib.error.HTTPError as e:
            evidence.update(status=e.code, final_url=e.geturl()
                            if hasattr(e, "geturl") else url,
                            etag=e.headers.get("ETag") if e.headers else None,
                            last_modified=e.headers.get("Last-Modified")
                            if e.headers else None)
            if e.code == 304:
                evidence["not_modified"] = True
                break
            if e.code in (401, 403, 429):
                evidence["blocked"] = True
                evidence["error"] = f"http {e.code} blocked"
                break
            last_error = f"http {e.code}"
        except Exception as e:  # red, TLS, timeout: evidencia y seguir
            last_error = f"{type(e).__name__}: {e}"[:200]
        if attempt < retries:
            time.sleep(1)
    if evidence["html"] is None and not evidence["not_modified"] \
            and not evidence["blocked"]:
        evidence["error"] = last_error or "fetch failed"
    evidence["duration_s"] = round(time.monotonic() - started, 3)
    return evidence
