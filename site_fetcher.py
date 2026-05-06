import re
from urllib.parse import urljoin, urlparse

import aiohttp
import asyncio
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


def _is_sufficient(content: str) -> bool:
    """Return True if content meets the minimum quality threshold."""
    if len(content) < 3000:
        return False
    sentence_count = len(re.findall(r"[.!?]+", content))
    return sentence_count >= 10


async def fetch_site_content(url: str) -> dict:
    """
    Async version: Fetch a carrier's recruiting site content for use in the appraisal chain.
    """
    headers = {"User-Agent": USER_AGENT}
    fetched_pages: list[str] = []
    final_url = url
    domain = ""

    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, headers=headers, allow_redirects=True) as resp:
                final_url = str(resp.url)
                domain = _get_domain(final_url)

                if resp.status in (403, 429, 503):
                    return {
                        "status": "blocked",
                        "url": final_url,
                        "domain": domain,
                        "content": "",
                        "error_message": (
                            f"Site is blocking automated access (HTTP {resp.status})."
                        ),
                        "fetched_pages": [final_url],
                    }

                if not resp.ok:
                    return {
                        "status": "error",
                        "url": final_url,
                        "domain": domain,
                        "content": "",
                        "error_message": f"HTTP {resp.status} response from {final_url}.",
                        "fetched_pages": [final_url],
                    }

                fetched_pages.append(final_url)
                text = await resp.text()
                all_content = _clean_content(text)

                soup = BeautifulSoup(text, "html.parser")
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
                        async with session.get(rec_url, headers=headers, allow_redirects=True, timeout=10) as rec_resp:
                            if rec_resp.ok:
                                rec_url_final = str(rec_resp.url)
                                fetched_pages.append(rec_url_final)
                                rec_text = await rec_resp.text()
                                all_content += "\n\n" + _clean_content(rec_text)
                    except Exception:
                        pass

                # Fallback: if content is still insufficient, try path-based and subdomain URLs.
                # Timeout is 6 s per request so worst-case (all 5 fail) stays ≤ 30 s.
                if not _is_sufficient(all_content):
                    parsed_final = urlparse(final_url)
                    scheme = parsed_final.scheme
                    base = f"{scheme}://{parsed_final.netloc}"
                    root_domain = domain  # already www-stripped by _get_domain
                    fallback_urls = [
                        f"{base}/careers",
                        f"{base}/drivers",
                        f"{scheme}://careers.{root_domain}",
                        f"{scheme}://drivers.{root_domain}",
                        f"{scheme}://jobs.{root_domain}",
                    ]
                    for fb_url in fallback_urls:
                        if fb_url.rstrip("/") in seen_urls:
                            continue
                        try:
                            async with session.get(fb_url, headers=headers, allow_redirects=True, timeout=6) as fb_resp:
                                if fb_resp.ok:
                                    fb_content = _clean_content(await fb_resp.text())
                                    if _is_sufficient(fb_content):
                                        fetched_pages.append(str(fb_resp.url))
                                        all_content += "\n\n" + fb_content
                                        seen_urls.add(fb_url.rstrip("/"))
                                        break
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

    except asyncio.TimeoutError:
        return {
            "status": "timeout",
            "url": final_url if final_url != url else url,
            "domain": domain if domain else _get_domain(url),
            "content": "",
            "error_message": "Request timed out after 10 seconds.",
            "fetched_pages": fetched_pages if fetched_pages else [url],
        }

    except aiohttp.ClientConnectionError:
        domain = _get_domain(url)
        return {
            "status": "error",
            "url": url,
            "domain": domain,
            "content": "",
            "error_message": (
                f"Unable to reach {domain or url}. The site may be down, "
                "blocking automated access, or the URL may be incorrect. "
                "Please paste the recruiting page content manually below."
            ),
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
