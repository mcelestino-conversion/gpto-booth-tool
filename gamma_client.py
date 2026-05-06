import os
import asyncio
import logging
import aiohttp

log = logging.getLogger(__name__)

GAMMA_API_BASE = "https://public-api.gamma.app/v1.0"
POLL_INTERVAL_SECS = 5
MAX_POLLS = 90

# Primary theme (new account: f8pxbydkw0l1m4u)
# Fallback theme (old account: ku7t7vg3fjg88ru) — used automatically if primary
# is not available in the active workspace.
THEME_PRIMARY  = "f8pxbydkw0l1m4u"
THEME_FALLBACK = "ku7t7vg3fjg88ru"


async def _post_generation(deck_text: str, theme_id: str, headers: dict, session: aiohttp.ClientSession):
    """
    Attempt to create a Gamma generation with the given theme.
    Returns (response_object, error_dict_or_None).
    error_dict is set only on unrecoverable errors; None means caller should
    inspect resp.status themselves.
    """
    payload = {
        "inputText": deck_text,
        "textMode": "generate",
        "format": "presentation",
        "numCards": 20,
        "themeId": theme_id,
        "exportAs": "pdf",
    }
    MAX_RETRIES = 3
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            async with session.post(
                f"{GAMMA_API_BASE}/generations",
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                text = await resp.text()
                print(f"[gamma] POST /generations theme={theme_id} status={resp.status} body={text[:500]}")
                log.info("[gamma] POST /generations theme=%s status=%s body=%s",
                         theme_id, resp.status, text[:500])
                return resp, None
        except asyncio.TimeoutError as exc:
            log.warning(f"[gamma] POST /generations timeout (attempt {attempt}/{MAX_RETRIES}): {exc}")
            if attempt == MAX_RETRIES:
                log.error("[gamma] POST /generations failed after retries due to timeout.")
                return None, {
                    "status": "failed",
                    "generation_id": None,
                    "gamma_url": None,
                    "pdf_url": None,
                    "error_message": f"Timeout while starting Gamma generation after {MAX_RETRIES} attempts: {exc}",
                }
            await asyncio.sleep(2)
        except Exception as exc:
            log.error("[gamma] POST /generations exception: %s", exc)
            return None, {
                "status": "failed",
                "generation_id": None,
                "gamma_url": None,
                "pdf_url": None,
                "error_message": f"Failed to start Gamma generation: {exc}",
            }


async def generate_gamma_deck(deck_text: str) -> dict:
    """
    Sends deck outline text to Gamma API and polls until complete.

    Tries THEME_PRIMARY first; if Gamma rejects it as unavailable in the
    current workspace (400), automatically retries with THEME_FALLBACK so
    the code works correctly regardless of which API key is active.

    Returns:
    {
        "status": "complete" | "failed" | "credits_exhausted",
        "generation_id": str | None,
        "gamma_url": str | None,
        "pdf_url": str | None,
        "error_message": str
    }
    """
    api_key = os.environ.get("GAMMA_API_KEY", "")
    if not api_key:
        return {
            "status": "failed",
            "generation_id": None,
            "gamma_url": None,
            "pdf_url": None,
            "error_message": "GAMMA_API_KEY environment variable is not set",
        }

    headers = {
        "Content-Type": "application/json",
        "X-API-KEY": api_key,
    }

    # ── Step 1: Create generation (with theme fallback) ────────────────
    data = None
    async with aiohttp.ClientSession() as session:
        for theme_id in (THEME_PRIMARY, THEME_FALLBACK):
            resp, hard_err = await _post_generation(deck_text, theme_id, headers, session)
            if hard_err:
                return hard_err

            status_code = resp.status
            text = await resp.text()
            try:
                body = await resp.json()
            except Exception:
                body = {}

            if status_code == 403:
                msg = body.get("message", "")
                if "credits" in msg.lower():
                    log.error("[gamma] Credits exhausted: %s", msg)
                    return {
                        "status": "credits_exhausted",
                        "generation_id": None,
                        "gamma_url": None,
                        "pdf_url": None,
                        "error_message": msg,
                    }

            if status_code == 400:
                msg = body.get("message", "")
                if "not available" in msg.lower() and theme_id == THEME_PRIMARY:
                    log.warning("[gamma] Primary theme %s not available — retrying with fallback %s",
                                THEME_PRIMARY, THEME_FALLBACK)
                    continue
                # Any other 400 is a hard failure
                return {
                    "status": "failed",
                    "generation_id": None,
                    "gamma_url": None,
                    "pdf_url": None,
                    "error_message": f"Gamma rejected generation request: {msg}",
                }

            if not resp.ok:
                try:
                    resp.raise_for_status()
                except Exception as exc:
                    log.error("[gamma] HTTP error: %s", exc)
                    return {
                        "status": "failed",
                        "generation_id": None,
                        "gamma_url": None,
                        "pdf_url": None,
                        "error_message": f"Failed to start Gamma generation: {exc}",
                    }

            data = body
            log.info("[gamma] Generation accepted with theme=%s", theme_id)
            break

        if data is None:
            return {
                "status": "failed",
                "generation_id": None,
                "gamma_url": None,
                "pdf_url": None,
                "error_message": f"Neither theme ({THEME_PRIMARY} / {THEME_FALLBACK}) is available in this workspace",
            }

        generation_id = data.get("generationId") or data.get("id")
        if not generation_id:
            log.error("[gamma] No generationId in response: %s", data)
            return {
                "status": "failed",
                "generation_id": None,
                "gamma_url": None,
                "pdf_url": None,
                "error_message": f"No generationId in Gamma response: {data}",
            }

        log.info("[gamma] Generation started: %s", generation_id)

        # ── Step 2: Poll until complete ────────────────────────────────────
        for attempt in range(1, MAX_POLLS + 1):
            await asyncio.sleep(POLL_INTERVAL_SECS)
            try:
                async with session.get(
                    f"{GAMMA_API_BASE}/generations/{generation_id}",
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as poll:
                    poll_text = await poll.text()
                    if attempt == 1:
                        print(f"[gamma] Poll 1 status={poll.status} body={poll_text[:500]}")
                        log.info("[gamma] Poll 1 status=%s body=%s", poll.status, poll_text[:500])
                    poll.raise_for_status()
                    try:
                        poll_data = await poll.json()
                    except Exception:
                        poll_data = {}
            except Exception as exc:
                log.warning("[gamma] Poll %d/%d failed: %s", attempt, MAX_POLLS, exc)
                continue

            status = poll_data.get("status", "")
            log.info("[gamma] Poll %d/%d — status: %s", attempt, MAX_POLLS, status)

            if status == "completed":
                gamma_url = poll_data.get("gammaUrl") or poll_data.get("url")
                pdf_url   = poll_data.get("exportUrl") or poll_data.get("pdfUrl")
                return {
                    "status": "complete",
                    "generation_id": generation_id,
                    "gamma_url": gamma_url,
                    "pdf_url": pdf_url,
                    "error_message": "",
                }

            if status == "failed":
                msg = (poll_data.get("errorMessage")
                       or poll_data.get("error")
                       or "Gamma reported generation failed")
                log.error("[gamma] Generation failed: %s", msg)
                return {
                    "status": "failed",
                    "generation_id": generation_id,
                    "gamma_url": None,
                    "pdf_url": None,
                    "error_message": msg,
                }

        # Timed out
        log.error("[gamma] Generation timed out after %d polls", MAX_POLLS)
        return {
            "status": "failed",
            "generation_id": generation_id,
            "gamma_url": None,
            "pdf_url": None,
            "error_message": f"Gamma generation timed out after {MAX_POLLS * POLL_INTERVAL_SECS}s",
        }
