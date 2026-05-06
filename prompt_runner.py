import re
import logging

log = logging.getLogger(__name__)

CIA_LOGO_B64 = "PD94bWwgdmVyc2lvbj0iMS4wIiBlbmNvZGluZz0iVVRGLTgiPz4KPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxMzkiIGhlaWdodD0iMzciIHZpZXdCb3g9IjAgMCAxMzkgMzciIGZpbGw9Im5vbmUiPgogIDxnIGNsaXAtcGF0aD0idXJsKCNjbGlwMF83NzlfNzg4KSI+CiAgICA8cGF0aCBkPSJNMTE5LjczMiAyOC4xNjEzSDBWMjcuMjcxN0wxMTkuNzMyIDI0Ljk4MDhDMTIwLjUxNCAyNC45ODA4IDEyMS4wNzcgMjQuNzkzOSAxMjEuNDQ1IDI0LjQxNjJDMTIyLjAzMyAyMy44MTEgMTIyLjEzNCAyMi42MjQ5IDEyMi4xMjIgMjIuMjYzNFYxMy44MDI0TDEyNS45OSAxOS4wNzQ4TDEyN ...[Truncated]"


def extract_scores(appraisal_text: str) -> dict:
    """
    Regex-only parser. Extracts the five pillar scores and weighted total
    from the appraisal output and returns them as a dict.

    Handles three formats the model produces:
      1. Pipe-wrapped Markdown table:  | Technical Readiness | 20% | 75 |
      2. Simple GFM table (no outer pipes):  Technical Readiness | 20% | 75
      3. Numbered-list inline:  Score: 75  or  Score: 75/100

    Returns a dict with keys:
        technical_score, ai_search_score, intent_score,
        authority_score, growth_score, score_total
    Values are int or None.
    """

    def _score_for_label(label):
        """
        Try three strategies in order. Return (int_score, raw_match_str) or (None, None).
        """
        escaped = re.escape(label)

        # Strategy 1: pipe-wrapped table  | Label | 20% | NN |
        m = re.search(
            r'\|\s*' + escaped + r'\s*\|\s*20%\s*\|\s*(\d+)\s*\|',
            appraisal_text, re.IGNORECASE
        )
        if m:
            return int(m.group(1)), m.group(0)

        # Strategy 2: simple GFM table  Label | 20% | NN  (line start, optional trailing pipe)
        m = re.search(
            r'^\s*' + escaped + r'\s*\|\s*20%\s*\|\s*(\d+)',
            appraisal_text, re.IGNORECASE | re.MULTILINE
        )
        if m:
            return int(m.group(1)), m.group(0)

        # Strategy 3: numbered-list inline  "Label\n   - Score: NN"  or  "Score: NN/100"
        # Allow "Score: NN." or "Score: NN/100" or "Score: NN " — stop at non-digit
        m = re.search(
            escaped + r'[^\n]{0,10}\n.*?[-\*]\s*Score:\s*(\d+)',
            appraisal_text, re.IGNORECASE | re.DOTALL
        )
        if m:
            span = appraisal_text[m.start(): m.start() + 300]
            m2 = re.search(
                escaped + r'[^\n]{0,10}\n.*?[-\*]\s*Score:\s*(\d+)',
                span, re.IGNORECASE | re.DOTALL
            )
            if m2:
                return int(m2.group(1)), m2.group(0)

        return None, None

    technical_score,  technical_raw  = _score_for_label('Technical Readiness')
    ai_search_score,  ai_raw         = _score_for_label('AI & Search Signal Clarity')
    intent_score,     intent_raw     = _score_for_label('Intent Capture and Intent Alignment')
    authority_score,  authority_raw  = _score_for_label('Content Authority Signals')
    growth_score,     growth_raw     = _score_for_label('Growth Readiness')

    # Weighted total: find "GPTO Recruiting Score" then grab the first "NN / 100"
    score_total = None
    total_raw   = None
    m = re.search(
        r'GPTO Recruiting Score.*?[\-\*\–]?\s*(\d+)\s*/\s*100',
        appraisal_text, re.IGNORECASE | re.DOTALL
    )
    if m:
        score_total = int(m.group(1))
        total_raw   = m.group(0)[-120:]

    return {
        'technical_score': technical_score,
        'ai_search_score': ai_search_score,
        'intent_score':    intent_score,
        'authority_score': authority_score,
        'growth_score':    growth_score,
        'score_total':     score_total,
        '_debug': {
            'technical_raw':  technical_raw,
            'ai_raw':         ai_raw,
            'intent_raw':     intent_raw,
            'authority_raw':  authority_raw,
            'growth_raw':     growth_raw,
            'total_raw':      total_raw,
        },
    }


def _count_meaningful_sentences(text):
    segments = re.split(r'[.!?]', text)
    return sum(1 for s in segments if len(s.split()) >= 8)


def run_prompt(
    prompt_text: str,
    prompt_name: str,
    temperature: float = 0.3,
    max_tokens: int = 8000,
) -> str:
    """
    Calls the OpenAI API with the fully constructed prompt input.
    prompt_text is the full input (prompt + carrier context + site content).
    prompt_name is used only for error messages.
    """
    import os
    from openai import OpenAI

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            f"OPENAI_API_KEY environment variable is not set "
            f"(step: {prompt_name})"
        )

    client = OpenAI(api_key=api_key)

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt_text}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
    except Exception as exc:
        raise RuntimeError(
            f"OpenAI API call failed at step '{prompt_name}': {exc}"
        ) from exc


def _build_carrier_context(carrier) -> str:
    """Build the carrier metadata block, including only fields that have values."""
    lines = []
    if carrier.company_name:
        lines.append(f"Company name: {carrier.company_name}")
    if carrier.website_url:
        lines.append(f"Website URL: {carrier.website_url}")
    if carrier.recruiting_focus:
        lines.append(f"Recruiting focus: {carrier.recruiting_focus}")
    if carrier.audience_type:
        lines.append(f"Audience type: {carrier.audience_type}")
    if carrier.geography:
        lines.append(f"Geography: {carrier.geography}")
    if carrier.notes:
        lines.append(f"Notes: {carrier.notes}")
    return "\n".join(lines)



import json
from models import Carrier
from site_fetcher import fetch_site_content
from prompts import load_prompt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

async def run_appraisal_chain(carrier_id, session: AsyncSession, skip_fetch=False):
    carrier = (await session.execute(select(Carrier).where(Carrier.carrier_id == carrier_id))).scalar_one_or_none()
    if not carrier:
        return

    if not skip_fetch:
        fetch_result = await fetch_site_content(carrier.website_url)

        carrier.fetch_status = fetch_result["status"]
        carrier.fetched_site_content = fetch_result["content"]
        carrier.fetched_pages = json.dumps(fetch_result["fetched_pages"])
        carrier.fetch_error_message = fetch_result["error_message"]
        if fetch_result["domain"]:
            carrier.domain = fetch_result["domain"]

        if fetch_result["status"] != "success":
            carrier.appraisal_status = "awaiting_manual_input"
            carrier.proposal_status = "skipped"
            carrier.deck_status = "skipped"
            carrier.content_source = "failed"
            await session.commit()
            return

        content = fetch_result["content"]
        char_count = len(content)
        sentence_count = _count_meaningful_sentences(content)

        if char_count < 3000:
            carrier.fetch_status = "insufficient_content"
            carrier.fetch_error_message = (
                f"Auto-fetch returned only {char_count} characters of content — "
                "likely a JavaScript-rendered site. Paste the recruiting page "
                "content manually below to proceed."
            )
            carrier.appraisal_status = "awaiting_manual_input"
            carrier.proposal_status = "skipped"
            carrier.deck_status = "skipped"
            carrier.content_source = "failed"
            await session.commit()
            return

        if sentence_count < 10:
            carrier.fetch_status = "insufficient_content"
            carrier.fetch_error_message = (
                f"Auto-fetch returned {char_count} characters but only "
                f"{sentence_count} meaningful sentences — content appears to be "
                "mostly navigation rather than driver-facing copy. Paste the "
                "recruiting page content manually below to proceed."
            )
            carrier.appraisal_status = "awaiting_manual_input"
            carrier.proposal_status = "skipped"
            carrier.deck_status = "skipped"
            carrier.content_source = "failed"
            await session.commit()
            return

        carrier.content_source = "auto_fetched"

    site_content = carrier.fetched_site_content or ""
    carrier_context = _build_carrier_context(carrier)

    # STEP 1 — Appraisal
    appraisal_text = None
    try:
        prompt_01 = load_prompt("01_appraisal.txt")
        print(f"[chain] 01_appraisal.txt loaded — first 100 chars: {prompt_01[:100]!r}")

        appraisal_input = (
            prompt_01
            + "\n\n--- CARRIER CONTEXT ---\n"
            + carrier_context
            + "\n\n--- FETCHED SITE CONTENT ---\n"
            + site_content
        )

        appraisal_text = await run_prompt(appraisal_input, "appraisal")

        carrier.appraisal_text = appraisal_text
        carrier.appraisal_status = "complete"
        await session.commit()

        # Extract and persist pillar scores (regex only, no LLM)
        scores = extract_scores(appraisal_text)
        if scores.get('technical_score') is not None:
            carrier.technical_score = scores['technical_score']
        if scores.get('ai_search_score') is not None:
            carrier.ai_search_score = scores['ai_search_score']
        if scores.get('intent_score') is not None:
            carrier.intent_score = scores['intent_score']
        if scores.get('authority_score') is not None:
            carrier.authority_score = scores['authority_score']
        if scores.get('growth_score') is not None:
            carrier.growth_score = scores['growth_score']
        if scores.get('score_total') is not None:
            carrier.score_total = scores['score_total']
        await session.commit()

    except Exception as exc:
        log.error("[chain] Step 1 (appraisal) failed: %s", exc)
        carrier.appraisal_text = f"FAILED: {exc}"
        carrier.appraisal_status = "failed"
        carrier.proposal_status = "skipped"
        carrier.deck_status = "skipped"
        await session.commit()
        return

    # STEP 2 — Proposal
    proposal_text = None
    try:
        prompt_02 = load_prompt("02_proposal.txt")
        print(f"[chain] 02_proposal.txt loaded — first 100 chars: {prompt_02[:100]!r}")

        proposal_input = (
            prompt_02
            + "\n\n--- APPRAISAL TO CONVERT ---\n"
            + appraisal_text
        )

        proposal_text = await run_prompt(proposal_input, "proposal")

        carrier.proposal_text = proposal_text
        carrier.proposal_status = "complete"
        await session.commit()

    except Exception as exc:
        log.error("[chain] Step 2 (proposal) failed: %s", exc)
        carrier.proposal_text = f"FAILED: {exc}"
        carrier.proposal_status = "failed"
        carrier.deck_status = "skipped"
        await session.commit()
        return

    # STEP 3 — Deck
    deck_text = None
    try:
        prompt_03 = load_prompt("03_deck.txt")
        print(f"[chain] 03_deck.txt loaded — first 100 chars: {prompt_03[:100]!r}")

        deck_input = (
            prompt_03
            + "\n\n--- SOURCE MATERIAL TO CONVERT ---\n"
            + proposal_text
        )

        deck_text = await run_prompt(deck_input, "deck")

        carrier.deck_text = deck_text
        carrier.deck_status = "complete"
        await session.commit()

    except Exception as exc:
        log.error("[chain] Step 3 (deck) failed: %s", exc)
        carrier.deck_text = f"FAILED: {exc}"
        carrier.deck_status = "failed"
        await session.commit()
        return

    # STEP 4 — Gamma Deck Generation
    try:
        from gamma_client import generate_gamma_deck
        print("[chain] Starting Gamma deck generation...")
        carrier.gamma_status = "pending"
        await session.commit()

        gamma_result = await generate_gamma_deck(deck_text)

        carrier.gamma_generation_id = gamma_result.get("generation_id")
        carrier.gamma_deck_url      = gamma_result.get("gamma_url")
        carrier.gamma_pdf_url       = gamma_result.get("pdf_url")
        carrier.gamma_status        = gamma_result.get("status", "failed")
        await session.commit()

        gamma_status = gamma_result.get("status")
        if gamma_status == "credits_exhausted":
            log.error("[chain] Gamma credits exhausted — deck unavailable. Refill at https://gamma.app/settings/billing")
        elif gamma_status == "failed":
            log.error("[chain] Gamma generation failed: %s", gamma_result.get("error_message"))
        else:
            print(f"[chain] Gamma complete — url: {gamma_result.get('gamma_url')}")

    except Exception as exc:
        log.error("[chain] Step 4 (gamma) exception: %s", exc)
        carrier.gamma_status = "failed"
        try:
            await session.commit()
        except Exception:
            pass
    # Chain continues regardless of Gamma outcome

    # STEP 5 — Package Snapshot
    try:
        prompt_05 = load_prompt("05_snapshot.txt")
        print(f"[chain] 05_snapshot.txt loaded — first 100 chars: {prompt_05[:100]!r}")
        carrier.snapshot_status = "pending"
        await session.commit()

        score_total     = carrier.score_total     or 0
        technical_score = carrier.technical_score or 0
        ai_search_score = carrier.ai_search_score or 0
        intent_score    = carrier.intent_score    or 0
        authority_score = carrier.authority_score or 0
        growth_score    = carrier.growth_score    or 0

        snapshot_input = (
            prompt_05
            + "\n\n--- PROPOSAL TO CONVERT ---\n"
            + proposal_text
            + "\n\n--- SCORE DATA ---\n"
            + "Total: "     + str(score_total)
            + "\nTechnical: " + str(technical_score)
            + "\nAI Search: " + str(ai_search_score)
            + "\nIntent: "    + str(intent_score)
            + "\nAuthority: " + str(authority_score)
            + "\nGrowth: "    + str(growth_score)
        )

        snapshot_html = await run_prompt(snapshot_input, "snapshot", temperature=0.2, max_tokens=16000)
        snapshot_html = snapshot_html.strip()
        if snapshot_html.startswith("```"):
            snapshot_html = re.sub(r'^```[a-z]*\n?', '', snapshot_html)
            snapshot_html = re.sub(r'\n?```$', '', snapshot_html).strip()
        logo_data_uri = f"data:image/svg+xml;base64,{CIA_LOGO_B64}"
        snapshot_html = snapshot_html.replace("{{LOGO_URL}}", logo_data_uri)
        carrier.snapshot_html   = snapshot_html
        carrier.snapshot_status = "complete"
        await session.commit()
        print("[chain] Snapshot complete")

    except Exception as exc:
        log.error("[chain] Step 5 (snapshot) failed: %s", exc)
        carrier.snapshot_status = "failed"
        try:
            await session.commit()
        except Exception:
            pass
    # Chain continues regardless of snapshot outcome

    # STEP 6 — Teaser
    try:
        prompt_04 = load_prompt("04_teaser.txt")
        print(f"[chain] 04_teaser.txt loaded — first 100 chars: {prompt_04[:100]!r}")

        company_name = carrier.company_name or carrier.domain or carrier.website_url

        teaser_input = (
            prompt_04
            + "\n\n--- COMPANY NAME ---\n"
            + company_name
            + "\n\n--- APPRAISAL ---\n"
            + appraisal_text
            + "\n\n--- PROPOSAL ---\n"
            + proposal_text
        )

        teaser_raw = await run_prompt(teaser_input, "teaser")

        carrier.teaser_subject_1 = teaser_raw
        await session.commit()

    except Exception as exc:
        log.error("[chain] Step 6 (teaser) failed: %s", exc)
        carrier.teaser_subject_1 = f"FAILED: {exc}"
        await session.commit()
        return


# ------------------------------------------------------------------ #
# STANDALONE — Regenerate Snapshot Only                               #
# ------------------------------------------------------------------ #

async def regenerate_snapshot_only(carrier_id: str, session: AsyncSession) -> None:
    carrier = (await session.execute(select(Carrier).where(Carrier.carrier_id == carrier_id))).scalar_one_or_none()
    if not carrier:
        raise ValueError(f"Carrier {carrier_id!r} not found")

    proposal_text = carrier.proposal_text or ""
    if not proposal_text.strip():
        raise ValueError("No stored proposal text — run the full chain first")

    try:
        prompt_05 = load_prompt("05_snapshot.txt")
        log.info("[regen-snapshot] 05_snapshot.txt loaded — first 100 chars: %r", prompt_05[:100])
        carrier.snapshot_status = "pending"
        await session.commit()

        score_total     = carrier.score_total     or 0
        technical_score = carrier.technical_score or 0
        ai_search_score = carrier.ai_search_score or 0
        intent_score    = carrier.intent_score    or 0
        authority_score = carrier.authority_score or 0
        growth_score    = carrier.growth_score    or 0

        snapshot_input = (
            prompt_05
            + "\n\n--- PROPOSAL TO CONVERT ---\n"
            + proposal_text
            + "\n\n--- SCORE DATA ---\n"
            + "Total: "       + str(score_total)
            + "\nTechnical: " + str(technical_score)
            + "\nAI Search: " + str(ai_search_score)
            + "\nIntent: "    + str(intent_score)
            + "\nAuthority: " + str(authority_score)
            + "\nGrowth: "    + str(growth_score)
        )

        snapshot_html = await run_prompt(snapshot_input, "snapshot", temperature=0.2, max_tokens=16000)
        snapshot_html = snapshot_html.strip()
        if snapshot_html.startswith("```"):
            snapshot_html = re.sub(r'^```[a-z]*\n?', '', snapshot_html)
            snapshot_html = re.sub(r'\n?```$', '', snapshot_html).strip()
        logo_data_uri = f"data:image/svg+xml;base64,{CIA_LOGO_B64}"
        snapshot_html = snapshot_html.replace("{{LOGO_URL}}", logo_data_uri)

        carrier.snapshot_html   = snapshot_html
        carrier.snapshot_status = "complete"
        await session.commit()
        log.info("[regen-snapshot] Snapshot regenerated for carrier %s", carrier_id)

    except Exception as exc:
        log.error("[regen-snapshot] Failed for carrier %s: %s", carrier_id, exc)
        carrier.snapshot_status = "failed"
        try:
            await session.commit()
        except Exception:
            pass
        raise
