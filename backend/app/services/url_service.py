import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse
import httpx
from bs4 import BeautifulSoup
from app.utils.text_chunker import normalize_text
from app.config import settings

class URLServiceError(RuntimeError):
    """Raised when URL content extraction fails."""


@dataclass(frozen=True)
class ExtractedContent:
    title: str
    content: str
    source_url: str


class URLService:
    """Fetch and extract readable content from public websites."""

    MAX_RESPONSE_BYTES = 1024 * 1024
    MAX_CONTENT_LENGTH = 100_000
    TIMEOUT = 10.0
    MAX_REDIRECTS = 5


    def validate_url(self, url: str) -> None:
        """Allow only configured, public HTTPS destinations."""

        try:
            parsed = urlparse(url)

            if parsed.scheme != "https":
                raise URLServiceError(
                    "Only HTTPS URLs are supported"
                )

            if not parsed.hostname:
                raise URLServiceError(
                    "Invalid URL hostname"
                )

            if (
                parsed.username is not None
                or parsed.password is not None
            ):
                raise URLServiceError(
                    "URLs containing credentials are not allowed"
                )

            if parsed.port not in {None, 443}:
                raise URLServiceError(
                    "Only standard HTTPS ports are allowed"
                )

            hostname = (
                parsed.hostname.lower().rstrip(".")
            )

            allowed_hosts = {
                host.lower().rstrip(".")
                for host in settings.url_allowed_hosts
            }

            if hostname not in allowed_hosts:
                raise URLServiceError(
                    "Website hostname is not in the allowed list"
                )

            addresses = socket.getaddrinfo(
                hostname,
                443,
                type=socket.SOCK_STREAM,
            )

            if not addresses:
                raise URLServiceError(
                    "Unable to resolve URL hostname"
                )

            for address in addresses:
                ip = ipaddress.ip_address(
                    address[4][0]
                )

                if not ip.is_global or ip.is_multicast:
                    raise URLServiceError(
                        "Private or restricted network URLs "
                        "are not allowed"
                    )

        except socket.gaierror as exc:
            raise URLServiceError(
                "Unable to resolve URL hostname"
            ) from exc

        except ValueError as exc:
            raise URLServiceError(
                "Invalid URL"
            ) from exc


    def fetch_html(self, url: str) -> tuple[bytes, str]:
        """Fetch HTML without following redirects."""

        self.validate_url(url)

        try:
            with httpx.Client(
                timeout=self.TIMEOUT,
                follow_redirects=False,
                trust_env=False,
                headers={
                    "User-Agent": "TuriumKnowledgeInbox/1.0",
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Encoding": "identity",
                },
            ) as client:

                with client.stream("GET", url) as response:

                    if response.is_redirect:
                        raise URLServiceError(
                            "Website redirects are not allowed"
                        )

                    response.raise_for_status()

                    content_type = (
                        response.headers
                        .get("content-type", "")
                        .split(";", 1)[0]
                        .strip()
                        .lower()
                    )

                    if content_type not in {
                        "text/html",
                        "application/xhtml+xml",
                    }:
                        raise URLServiceError(
                            "URL does not contain HTML content"
                        )

                    body = bytearray()

                    for chunk in response.iter_bytes(
                        chunk_size=8192
                    ):
                        body.extend(chunk)

                        if len(body) > self.MAX_RESPONSE_BYTES:
                            raise URLServiceError(
                                "Website response is too large"
                            )

                    return bytes(body), str(response.url)

        except httpx.TimeoutException as exc:
            raise URLServiceError(
                "Website request timed out"
            ) from exc

        except httpx.HTTPStatusError as exc:
            raise URLServiceError(
                f"Website returned HTTP "
                f"{exc.response.status_code}"
            ) from exc

        except httpx.RequestError as exc:
            raise URLServiceError(
                "Unable to fetch website content"
            ) from exc


    def extract_html(
        self,
        html: bytes | str,
        source_url: str,
    ) -> ExtractedContent:
        """Extract title and readable text from HTML."""
        soup = BeautifulSoup(html, "html.parser")

        title = (
            soup.title.get_text(" ", strip=True)
            if soup.title
            else ""
        )

        if not title:
            heading = soup.find("h1")

            if heading:
                title = heading.get_text(" ", strip=True)

        if not title:
            title = urlparse(source_url).hostname or "Untitled"

        for element in soup.find_all(
            [
                "script",
                "style",
                "nav",
                "footer",
                "header",
                "aside",
                "noscript",
                "iframe",
                "form",
                "svg",
            ]
        ):
            element.decompose()

        main_content = (
            soup.find("main")
            or soup.find("article")
            or soup.body
            or soup
        )

        content = normalize_text(
            main_content.get_text(
                separator="\n",
                strip=True,
            )
        )

        if not content:
            raise URLServiceError(
                "No readable content found on the website"
            )

        if len(content) > self.MAX_CONTENT_LENGTH:
            raise URLServiceError(
                "Extracted content exceeds the allowed limit"
            )

        return ExtractedContent(
            title=title[:255],
            content=content,
            source_url=source_url,
        )

    def extract(self, url: str) -> ExtractedContent:
        """Fetch a public website and extract its content."""
        html, final_url = self.fetch_html(url)

        return self.extract_html(html, final_url)


url_service = URLService()
