"""SSRF-hardened image download for NawStore Locket backend.

Only HTTPS, only an allowlist of Locket image hosts, only public IP addresses,
no redirects, bounded size and time. The caller downloads source photos; no
other module opens arbitrary URLs.
"""
from __future__ import annotations

import ipaddress
import socket
import ssl
import time
from dataclasses import dataclass
from urllib.parse import urlsplit
import http.client

DEFAULT_HOSTS = (
    "firebasestorage.googleapis.com",
    "storage.googleapis.com",
    "cdn.locketcamera.com",
    # Entries starting with "." also allow every subdomain (Locket / Firebase storage
    # can hand out bucket-style hosts such as <bucket>.storage.googleapis.com).
    ".storage.googleapis.com",
    ".firebasestorage.app",
    ".appspot.com",
    ".googleusercontent.com",
    ".locketcamera.com",
)


def host_allowed(host: str, allowed_hosts) -> bool:
    for entry in allowed_hosts:
        if entry.startswith("."):
            if host.endswith(entry) and len(host) > len(entry):
                return True
        elif host == entry:
            return True
    return False
MIB = 1024 * 1024


class DownloadError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code


def is_public_address(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast and not ip.is_reserved and not ip.is_unspecified


@dataclass(frozen=True)
class ValidatedUrl:
    url: str
    host: str
    path: str
    query: str
    addresses: tuple[str, ...]


def validate_input_url(value: str, allowed_hosts, timeout: float = 3) -> ValidatedUrl:
    if not isinstance(value, str) or not value or len(value) > 4096 or "#" in value:
        raise DownloadError("unsafe_image_url", "Invalid image URL")
    try:
        parts = urlsplit(value)
        host = (parts.hostname or "").lower()
        port = parts.port
    except ValueError:
        raise DownloadError("unsafe_image_url", "Invalid image URL")
    if parts.scheme != "https" or not host or "@" in parts.netloc or port not in (None, 443):
        raise DownloadError("unsafe_image_url", "The image URL must use an approved HTTPS host.")
    if not host_allowed(host, allowed_hosts):
        raise DownloadError("unsafe_image_url", "The image URL must use an approved HTTPS image host.")
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        addresses = tuple(dict.fromkeys(i[4][0] for i in infos))
    except OSError:
        raise DownloadError("image_dns_failed", "The image host could not be resolved.")
    if not addresses:
        raise DownloadError("image_dns_failed", "The image host could not be resolved.")
    if any(not is_public_address(a) for a in addresses):
        raise DownloadError("unsafe_image_host", "The image host must resolve to public addresses.")
    return ValidatedUrl(value, host, parts.path or "/", parts.query, addresses)


def download_image(url: ValidatedUrl, *, max_bytes: int = 10 * MIB, timeout: float = 8) -> tuple[bytes, str]:
    """Fetch over a pinned-address HTTPS connection, no redirects, bounded."""
    deadline = time.monotonic() + timeout
    ctx = ssl.create_default_context()
    last_err = None
    for address in url.addresses:
        try:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise DownloadError("image_download_failed")
            raw = socket.create_connection((address, 443), timeout=remaining)
            try:
                sock = ctx.wrap_socket(raw, server_hostname=url.host)
            except Exception:
                raw.close()
                raise
            conn = http.client.HTTPSConnection(url.host, timeout=remaining)
            conn.sock = sock
            target = url.path + (("?" + url.query) if url.query else "")
            conn.request("GET", target, headers={
                "Host": url.host,
                "Accept": "image/png,image/jpeg,image/webp",
                "User-Agent": "NawStoreLocket/1.0",
                "Connection": "close",
            })
            sock.settimeout(max(0.001, deadline - time.monotonic()))
            resp = conn.getresponse()
            if 300 <= resp.status < 400:
                conn.close()
                raise DownloadError("image_download_failed", "Redirects are not followed.")
            if not 200 <= resp.status < 300:
                conn.close()
                raise DownloadError("image_download_failed", "The input image could not be downloaded.")
            ctype = resp.getheader("Content-Type", "").split(";", 1)[0].strip().lower()
            clen = resp.getheader("Content-Length")
            if clen is not None and (not clen.isdigit() or int(clen) > max_bytes):
                conn.close()
                raise DownloadError("image_download_failed", "Image too large.")
            chunks, size = [], 0
            while True:
                if time.monotonic() > deadline:
                    conn.close()
                    raise DownloadError("image_download_failed", "Timed out.")
                chunk = resp.read1(min(64 * 1024, max_bytes + 1 - size))
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
                if size > max_bytes:
                    conn.close()
                    raise DownloadError("image_download_failed", "Image too large.")
            conn.close()
            data = b"".join(chunks)
            if ctype not in ("image/png", "image/jpeg", "image/webp"):
                raise DownloadError("unsupported_image", "Use a PNG, JPEG or WebP image.")
            return data, ctype
        except DownloadError:
            raise
        except Exception as e:  # try next address
            last_err = e
            continue
    raise DownloadError("image_download_failed", str(last_err) if last_err else "download failed")
