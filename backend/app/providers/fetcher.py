import asyncio
import ipaddress
import socket
import ssl
from collections.abc import Awaitable, Callable, Collection
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin

import certifi
import httpx

from ..budget import Budget
from ..config import AppConfig, SourcesConfig
from ..settings import BACKEND_DIR
from .source_urls import has_unsafe_url_chars, source_target

REDIRECTS = {301, 302, 303, 307, 308}
MAX_REDIRECTS = 3
PDF_MAGIC = b"%PDF-"
DEFAULT_CA_BUNDLE = BACKEND_DIR / "config" / "extra-ca.pem"
type Resolver = Callable[[str], Awaitable[list[str]]]
NAT64_NETWORKS = tuple(
    ipaddress.IPv6Network(network) for network in ("64:ff9b::/96", "64:ff9b:1::/48")
)


@dataclass(frozen=True)
class FetchedDocument:
    body: bytes
    content_type: str | None
    final_url: str


class FetchError(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


async def _resolve(host: str) -> list[str]:
    results = await asyncio.get_running_loop().getaddrinfo(
        host, 443, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM
    )
    return [str(result[4][0]) for result in results]


def _public_ip(value: str) -> str:
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        raise FetchError("fetch_blocked") from None
    if not address.is_global or address.is_multicast or address.is_reserved:
        raise FetchError("fetch_blocked")
    if isinstance(address, ipaddress.IPv6Address) and (
        address.scope_id is not None
        or address.is_site_local
        or address.ipv4_mapped is not None
        or address.sixtofour is not None
        or address.teredo is not None
        or any(address in network for network in NAT64_NETWORKS)
    ):
        raise FetchError("fetch_blocked")
    return str(address)


def _ssl_context(extra_ca_bundle: Path | None) -> ssl.SSLContext:
    context = ssl.create_default_context(cafile=certifi.where())
    if extra_ca_bundle is not None:
        context.load_verify_locations(cafile=str(extra_ca_bundle))
    return context


class SafeFetcher:
    def __init__(
        self,
        config: AppConfig,
        sources: SourcesConfig,
        budget: Budget,
        *,
        extra_ca_bundle: Path | None = DEFAULT_CA_BUNDLE,
        resolver: Resolver = _resolve,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self.sources = sources
        self.budget = budget
        self.resolver = resolver
        self.transport = transport
        self.verify = _ssl_context(extra_ca_bundle)

    async def fetch(self, url: str, *, search_urls: Collection[str]) -> FetchedDocument:
        if url not in search_urls:
            raise FetchError("fetch_blocked")
        addresses: dict[str, str] = {}
        try:
            async with asyncio.timeout(self.config.timeouts_s.fetch_total):
                for redirects in range(MAX_REDIRECTS + 1):
                    validated = source_target(url, self.sources)
                    if validated is None:
                        raise FetchError("fetch_blocked")
                    target, _source = validated
                    result = await self._hop(target, target.host, addresses)
                    if isinstance(result, FetchedDocument):
                        return result
                    if redirects == MAX_REDIRECTS:
                        raise FetchError("fetch_blocked")
                    url = urljoin(str(target), result)
        except (TimeoutError, httpx.TimeoutException):
            raise FetchError("timeout") from None
        except (OSError, httpx.HTTPError):
            raise FetchError("source_unreadable") from None
        except (ValueError, httpx.InvalidURL):
            raise FetchError("fetch_blocked") from None
        raise AssertionError("Unreachable redirect state")

    async def _hop(
        self, target: httpx.URL, host: str, addresses: dict[str, str]
    ) -> FetchedDocument | str:
        reservation = await self.budget.reserve("fetch")
        certain = False
        try:
            if host not in addresses:
                resolved = await self.resolver(host)
                checked = [_public_ip(value) for value in resolved]
                if not checked:
                    raise FetchError("source_unreadable")
                addresses[host] = checked[0]
            pinned = target.copy_with(host=addresses[host])
            await self.budget.ensure_enabled()
            # A fresh connection per hop prevents reuse across hostnames on the same IP.
            async with (
                httpx.AsyncClient(
                    verify=self.verify,
                    trust_env=False,
                    transport=self.transport,
                    follow_redirects=False,
                    timeout=httpx.Timeout(
                        self.config.timeouts_s.fetch_total,
                        connect=self.config.timeouts_s.fetch_connect,
                    ),
                ) as client,
                client.stream(
                    "GET",
                    pinned,
                    headers={"Host": host, "Accept-Encoding": "identity"},
                    extensions={"sni_hostname": host},
                ) as response,
            ):
                if response.status_code in REDIRECTS:
                    locations = response.headers.get_list("location")
                    if len(locations) != 1 or not locations[0]:
                        raise FetchError("fetch_blocked")
                    location = locations[0]
                    if has_unsafe_url_chars(location):
                        raise FetchError("fetch_blocked")
                    certain = True
                    return location
                if not response.is_success:
                    certain = True
                    raise FetchError("source_unreadable")
                body = await self._read(response)
                certain = True
                return FetchedDocument(
                    body, response.headers.get("content-type"), str(target)
                )
        finally:
            await self.budget.settle(reservation, certain=certain)

    async def _read(self, response: httpx.Response) -> bytes:
        if response.headers.get("content-encoding", "identity").lower() != "identity":
            raise FetchError("source_unreadable")
        media_type = (
            response.headers.get("content-type", "").partition(";")[0].strip().lower()
        )
        max_html, max_pdf = self.config.html.max_bytes, self.config.pdf.max_bytes
        body = bytearray()
        limit: int | None = None
        async for chunk in response.aiter_bytes(chunk_size=65536):
            body.extend(chunk)
            if limit is None and len(body) >= len(PDF_MAGIC):
                limit = self._body_limit(body, media_type, max_html, max_pdf)
            if len(body) > (max(max_html, max_pdf) if limit is None else limit):
                raise FetchError("source_unreadable")
        if limit is None and len(body) > self._body_limit(
            body, media_type, max_html, max_pdf
        ):
            raise FetchError("source_unreadable")
        return bytes(body)

    @staticmethod
    def _body_limit(
        body: bytearray, media_type: str, max_html: int, max_pdf: int
    ) -> int:
        if body.startswith(PDF_MAGIC):
            return max_pdf
        if media_type == "text/html":
            return max_html
        raise FetchError("source_unreadable")
