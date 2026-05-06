import os
import time
import logging
import requests

log = logging.getLogger(__name__)

GAMMA_API_BASE = "https://public-api.gamma.app/v1.0"
POLL_INTERVAL_SECS = 5
MAX_POLLS = 90


def generate_gamma_deck(deck_text: str) -> dict:
    """
    Sends deck outline text to Gamma API and polls until complete.

    Returns:
    {
        "status": "complete" | "failed",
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

    # ── Step 1: Create generation ──────────────────────────────────────
    payload = {
        "inputText": deck_text,
        "textMode": "generate",
        "format": "presentation",
        "numCards": 20,
        "themeId": "ku7t7vg3fjg88ru",
        "exportAs": "pdf",
    }

    try:
        resp = requests.post(
            f"{GAMMA_API_BASE}/generations",
            json=payload,
            headers=headers,
            timeout=30,
        )
        print(f"[gamma] POST /generations status={resp.status_code} body={resp.text[:1000]}")
        log.error("[gamma] POST /generations status=%s body=%s", resp.status_code, resp.text[:1000])
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        log.error("[gamma] POST /generations failed: %s", exc)
        return {
            "status": "failed",
            "generation_id": None,
            "gamma_url": None,
            "pdf_url": None,
            "error_message": f"Failed to start Gamma generation: {exc}",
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
        time.sleep(POLL_INTERVAL_SECS)
        try:
            poll = requests.get(
                f"{GAMMA_API_BASE}/generations/{generation_id}",
                headers=headers,
                timeout=30,
            )
            if attempt == 1:
                print(f"[gamma] Poll 1 status={poll.status_code} body={poll.text[:1000]}")
                log.error("[gamma] Poll 1 status=%s body=%s", poll.status_code, poll.text[:1000])
            poll.raise_for_status()
            poll_data = poll.json()
        except Exception as exc:
            log.warning("[gamma] Poll %d/%d failed: %s", attempt, MAX_POLLS, exc)
            continue

        status = poll_data.get("status", "")
        log.info("[gamma] Poll %d/%d — status: %s", attempt, MAX_POLLS, status)

        if status == "completed":
            gamma_url = poll_data.get("gammaUrl") or poll_data.get("url")
            pdf_url = poll_data.get("exportUrl") or poll_data.get("pdfUrl")
            return {
                "status": "complete",
                "generation_id": generation_id,
                "gamma_url": gamma_url,
                "pdf_url": pdf_url,
                "error_message": "",
            }

        if status == "failed":
            msg = poll_data.get("errorMessage") or poll_data.get("error") or "Gamma reported generation failed"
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
