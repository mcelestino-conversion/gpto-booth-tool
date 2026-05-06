import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)

RECRUITING_KEYWORDS = [
    "drivers",
    "careers",
    "jobs",
    "apply",
    "join",
    "employment",
    "hiring",
    "recruiting",
]

MAX_CONTENT_CHARS = 15_000


def _get_domain(url: str) -> str:
    parsed = urlparse(url)
    domain = parsed.netloc
    if domain.startswith("www."):
        domain = domain[4:]
    return domain


def _clean_content(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]*\n+", "\n\n", text)
    return text.strip()


def _is_recruiting_link(path: str, text: str) -> bool:
    path_lower = path.lower()
    text_lower = text.lower()
    return any(kw in path_lower or kw in text_lower for kw in RECRUITING_KEYWORDS)


def _same_domain(base_url: str, link_url: str) -> bool:
    base_netloc = urlparse(base_url).netloc
    link_netloc = urlparse(link_url).netloc
    return (not link_netloc) or base_netloc == link_netloc


def fetch_site_content(url: str) -> dict:
    """
    Fetch a carrier's recruiting site content for use in the appraisal chain.

    Returns a dict with:
        - status: "success" | "blocked" | "timeout" | "error"
        - url: the final URL after any redirects
        - domain: cleaned domain (e.g. "oakleytransport.com")
        - content: cleaned text content (up to 15,000 characters),
          or empty string on failure
        - error_message: human-readable error if status != "success",
          else empty string
        - fetched_pages: list of URLs actually fetched (homepage plus any
          recruiting pages)
    """
    headers = {"User-Agent": USER_AGENT}
    fetched_pages: list[str] = []
    final_url = url
    domain = ""

    try:
        resp = requests.get(url, headers=headers, timeout=10, allow_redirects=True)
        final_url = resp.url
        domain = _get_domain(final_url)

        if resp.status_code in (403, 429, 503):
            return {
                "status": "blocked",
                "url": final_url,
                "domain": domain,
                "content": "",
                "error_message": (
                    f"Site is blocking automated access (HTTP {resp.status_code})."
                ),
                "fetched_pages": [final_url],
            }

        if not resp.ok:
            return {
                "status": "error",
                "url": final_url,
                "domain": domain,
                "content": "",
                "error_message": f"HTTP {resp.status_code} response from {final_url}.",
                "fetched_pages": [final_url],
            }

        fetched_pages.append(final_url)
        all_content = _clean_content(resp.text)

        soup = BeautifulSoup(resp.text, "html.parser")
        seen_urls: set[str] = {final_url.rstrip("/")}
        recruiting_links: list[str] = []

        for tag in soup.find_all("a", href=True):
            href = tag.get("href", "").strip()
            link_text = tag.get_text(strip=True)
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            abs_url = urljoin(final_url, href)
            parsed_link = urlparse(abs_url)
            if parsed_link.scheme not in ("http", "https"):
                continue
            if not _same_domain(final_url, abs_url):
                continue
            norm = abs_url.rstrip("/")
            if norm in seen_urls:
                continue
            if _is_recruiting_link(parsed_link.path, link_text):
                recruiting_links.append(abs_url)
                seen_urls.add(norm)
            if len(recruiting_links) >= 2:
                break

        for rec_url in recruiting_links[:2]:
            try:
                rec_resp = requests.get(
                    rec_url, headers=headers, timeout=10, allow_redirects=True
                )
                if rec_resp.ok:
                    fetched_pages.append(rec_resp.url)
                    all_content += "\n\n" + _clean_content(rec_resp.text)
            except Exception:
                pass

        if len(all_content) > MAX_CONTENT_CHARS:
            truncated = all_content[:MAX_CONTENT_CHARS]
            last_sentence_end = max(
                truncated.rfind("."),
                truncated.rfind("!"),
                truncated.rfind("?"),
            )
            if last_sentence_end > int(MAX_CONTENT_CHARS * 0.8):
                truncated = truncated[: last_sentence_end + 1]
            all_content = truncated

        return {
            "status": "success",
            "url": final_url,
            "domain": domain,
            "content": all_content,
            "error_message": "",
            "fetched_pages": fetched_pages,
        }

    except requests.exceptions.Timeout:
        return {
            "status": "timeout",
            "url": final_url if final_url != url else url,
            "domain": domain if domain else _get_domain(url),
            "content": "",
            "error_message": "Request timed out after 10 seconds.",
            "fetched_pages": fetched_pages if fetched_pages else [url],
        }

    except requests.exceptions.ConnectionError as exc:
        return {
            "status": "error",
            "url": url,
            "domain": _get_domain(url),
            "content": "",
            "error_message": f"Connection error: {str(exc)[:300]}",
            "fetched_pages": [url],
        }

    except Exception as exc:
        return {
            "status": "error",
            "url": url,
            "domain": _get_domain(url),
            "content": "",
            "error_message": f"Unexpected error: {str(exc)[:300]}",
            "fetched_pages": [url],
        }
