from urllib.parse import urlsplit

import httpx

from ..config import SourceConfig, SourcesConfig


def has_unsafe_url_chars(value: str) -> bool:
    return "\\" in value or any(ord(char) <= 32 or ord(char) == 127 for char in value)


def source_target(
    url: str, sources: SourcesConfig
) -> tuple[httpx.URL, SourceConfig] | None:
    """Parse a candidate URL with the same allowlist rules for search and fetch."""
    if has_unsafe_url_chars(url):
        return None
    try:
        parts = urlsplit(url)
        if (
            parts.scheme != "https"
            or parts.hostname is None
            or parts.username is not None
            or parts.password is not None
            or parts.port not in {None, 443}
            or parts.netloc.endswith(":")
        ):
            return None
        target = httpx.URL(url)
    except (ValueError, httpx.InvalidURL):
        return None
    host = target.raw_host.decode("ascii")
    if host != parts.hostname.lower():
        return None
    source = sources.match_host(host)
    return None if source is None else (target, source)
