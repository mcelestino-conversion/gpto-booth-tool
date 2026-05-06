import json
import os
import uuid
from io import BytesIO, StringIO
from datetime import datetime
from urllib.parse import urlparse
import csv
import html
import struct
from zipfile import ZipFile
from xml.etree import ElementTree as ET


from fastapi import FastAPI, Request, HTTPException, Depends, Query
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from models import Carrier, SpeakeasyCarrier, AsyncSessionLocal
from prompt_runner import run_appraisal_chain
from speakeasy import lookup_speakeasy_password


# FastAPI app setup
database_url = os.environ.get("DATABASE_URL", "")

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


# Async DB session dependency for FastAPI
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from typing import AsyncGenerator

async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


def normalize_speakeasy_password(password):
    return (password or "").strip()


def speakeasy_password_key(password):
    return normalize_speakeasy_password(password).casefold()


def find_speakeasy_site_by_password(password):
    normalized_password = normalize_speakeasy_password(password)
    if not normalized_password:
        return None
    return SpeakeasyCarrier.query.filter(
        func.lower(func.trim(SpeakeasyCarrier.password)) == normalized_password.lower()
    ).first()


def get_mode():
    # TODO: Replace with async session logic
    return "staff"


def parse_site_manager_upload(uploaded_file):
    filename = (uploaded_file.filename or "").lower()
    raw_bytes = uploaded_file.read()
    if not raw_bytes:
        raise ValueError("The uploaded file is empty.")

    if filename.endswith(".csv"):
        return parse_site_manager_csv(raw_bytes)

    if filename.endswith(".xlsx"):
        return parse_site_manager_xlsx(raw_bytes)

    if filename.endswith(".xls"):
        return parse_site_manager_xls(raw_bytes)

    raise ValueError("Please upload a CSV, XLSX, or XLS file.")


def parse_site_manager_csv(raw_bytes):
    decoded = raw_bytes.decode("utf-8-sig")
    reader = csv.DictReader(StringIO(decoded))
    return normalize_site_manager_rows(reader)


def parse_site_manager_xlsx(raw_bytes):
    with ZipFile(BytesIO(raw_bytes)) as workbook:
        shared_strings = []
        if "xl/sharedStrings.xml" in workbook.namelist():
            shared_root = ET.fromstring(workbook.read("xl/sharedStrings.xml"))
            namespace = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            for si in shared_root.findall("main:si", namespace):
                text_parts = [node.text or "" for node in si.findall(".//main:t", namespace)]
                shared_strings.append("".join(text_parts))

        sheet_root = ET.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
        namespace = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        rows = []
        for row in sheet_root.findall("main:sheetData/main:row", namespace):
            values = []
            for cell in row.findall("main:c", namespace):
                cell_type = cell.attrib.get("t")
                value_node = cell.find("main:v", namespace)
                value = value_node.text if value_node is not None else ""
                if cell_type == "s" and value:
                    value = shared_strings[int(value)]
                values.append(value or "")
            rows.append(values)

    if not rows:
        raise ValueError("The uploaded spreadsheet is empty.")

    headers = [header.strip() for header in rows[0]]
    dict_rows = []
    for row in rows[1:]:
        padded = row + [""] * (len(headers) - len(row))
        dict_rows.append(dict(zip(headers, padded)))
    return normalize_site_manager_rows(dict_rows)


def parse_site_manager_xls(raw_bytes):
    if raw_bytes[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise ValueError("The XLS file is not a valid Excel workbook.")

    workbook_stream, offset, sst = extract_xls_workbook_stream(raw_bytes)
    rows = parse_xls_sheet_rows(workbook_stream, offset, sst)
    if not rows:
        raise ValueError("The uploaded spreadsheet is empty.")

    headers = [str(header).strip() for header in rows[0]]
    dict_rows = []
    for row in rows[1:]:
        padded = row + [""] * (len(headers) - len(row))
        dict_rows.append(dict(zip(headers, padded)))
    return normalize_site_manager_rows(dict_rows)


def extract_xls_workbook_stream(raw_bytes):
    sector_size = 1 << struct.unpack_from("<H", raw_bytes, 30)[0]
    short_sector_size = 1 << struct.unpack_from("<H", raw_bytes, 32)[0]
    dir_start = struct.unpack_from("<I", raw_bytes, 48)[0]
    mini_stream_cutoff = struct.unpack_from("<I", raw_bytes, 56)[0]
    mini_fat_start = struct.unpack_from("<I", raw_bytes, 60)[0]
    mini_fat_sectors = struct.unpack_from("<I", raw_bytes, 64)[0]
    difat_start = struct.unpack_from("<I", raw_bytes, 68)[0]
    difat_sectors = struct.unpack_from("<I", raw_bytes, 72)[0]

    def sector_offset(sector_id):
        return (sector_id + 1) * sector_size

    difat_entries = list(struct.unpack_from("<109I", raw_bytes, 76))
    next_difat = difat_start
    for _ in range(difat_sectors):
        if next_difat in (0xFFFFFFFE, 0xFFFFFFFF):
            break
        offset = sector_offset(next_difat)
        difat_entries.extend(struct.unpack_from(f"<{(sector_size // 4) - 1}I", raw_bytes, offset))
        next_difat = struct.unpack_from("<I", raw_bytes, offset + sector_size - 4)[0]

    fat = []
    for sector_id in difat_entries:
        if sector_id in (0xFFFFFFFF, 0xFFFFFFFE):
            continue
        offset = sector_offset(sector_id)
        fat.extend(struct.unpack_from(f"<{sector_size // 4}I", raw_bytes, offset))

    # Minimal stub: return the workbook_stream, offset=0, and empty sst for compatibility
    # Real implementation should extract the correct offset and SST (shared string table)
    return raw_bytes, 0, []


def parse_xls_sst(payload):
    strings = []
    if len(payload) < 8:
        return strings
    total_strings = struct.unpack_from("<I", payload, 4)[0]
    offset = 8
    for _ in range(total_strings):
        if offset + 3 > len(payload):
            break
        char_count = struct.unpack_from("<H", payload, offset)[0]
        offset += 2
        option_flags = payload[offset]
        offset += 1
        is_unicode = option_flags & 0x01
        has_rich_text = option_flags & 0x08
        has_asian = option_flags & 0x04
        rich_text_runs = struct.unpack_from("<H", payload, offset)[0] if has_rich_text else 0
        if has_rich_text:
            offset += 2
        asian_size = struct.unpack_from("<I", payload, offset)[0] if has_asian else 0
        if has_asian:
            offset += 4
        if is_unicode:
            byte_length = char_count * 2
            text = payload[offset:offset + byte_length].decode("utf-16le", errors="ignore")
            offset += byte_length
        else:
            text = payload[offset:offset + char_count].decode("latin1", errors="ignore")
            offset += char_count
        if has_rich_text:
            offset += rich_text_runs * 4
        if has_asian:
            offset += asian_size
        strings.append(text)
    return strings


def parse_xls_sheet_rows(workbook_stream, offset, sst):
    rows = {}
    position = offset
    while position + 4 <= len(workbook_stream):
        record_id, record_length = struct.unpack_from("<HH", workbook_stream, position)
        position += 4
        payload = workbook_stream[position:position + record_length]
        position += record_length

        if record_id == 0x000A:
            break
        if record_id not in (0x00FD, 0x0204, 0x027E):
            continue
        if len(payload) < 6:
            continue
        row_idx, col_idx = struct.unpack_from("<HH", payload, 0)
        rows.setdefault(row_idx, {})
        if record_id == 0x00FD and len(payload) >= 10:
            sst_index = struct.unpack_from("<I", payload, 6)[0]
            rows[row_idx][col_idx] = sst[sst_index] if sst_index < len(sst) else ""
        elif record_id == 0x0204 and len(payload) >= 8:
            text_length = payload[6]
            rows[row_idx][col_idx] = payload[8:8 + text_length].decode("latin1", errors="ignore")
        elif record_id == 0x027E and len(payload) >= 14:
            rk_value = struct.unpack_from("<I", payload, 10)[0]
            rows[row_idx][col_idx] = str(parse_xls_rk_value(rk_value))

    normalized_rows = []
    for row_idx in sorted(rows):
        columns = rows[row_idx]
        max_col = max(columns) if columns else -1
        normalized_rows.append([str(columns.get(col, "")).strip() for col in range(max_col + 1)])
    return normalized_rows


def parse_xls_rk_value(rk_value):
    is_integer = rk_value & 0x02
    divide_by_100 = rk_value & 0x01
    if is_integer:
        value = rk_value >> 2
    else:
        raw = struct.pack("<Q", (rk_value & 0xFFFFFFFC) << 32)
        value = struct.unpack("<d", raw)[0]
    if divide_by_100:
        value /= 100
    return int(value) if isinstance(value, float) and value.is_integer() else value


def normalize_site_manager_rows(rows):
    normalized = []
    required_columns = {"password", "client_url", "client_name"}
    seen_columns = set()

    for row in rows:
        cleaned = {str(key).strip().lower(): (value or "").strip() for key, value in row.items() if key}
        seen_columns.update(cleaned.keys())
        normalized.append(cleaned)

    missing = required_columns - seen_columns
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise ValueError(f"Missing required columns: {missing_list}.")

    return [
        {
            "password": row.get("password", "").strip(),
            "website_url": row.get("client_url", "").strip(),
            "carrier_name": row.get("client_name", "").strip(),
        }
        for row in normalized
        if row.get("password", "").strip() or row.get("client_url", "").strip() or row.get("client_name", "").strip()
    ]


def build_site_manager_preview(rows):
    preview_rows = []
    seen_password_rows = {}
    for index, row in enumerate(rows, start=2):
        password = normalize_speakeasy_password(row["password"])
        website_url = row["website_url"]
        carrier_name = row["carrier_name"]
        password_key = speakeasy_password_key(password)
        duplicate_row_number = seen_password_rows.get(password_key) if password_key else None
        existing = find_speakeasy_site_by_password(password)

        issues = []
        action = "create"
        if not password:
            issues.append("Missing password")
        elif duplicate_row_number:
            issues.append(f"Duplicate password already used on row {duplicate_row_number}")
        if not website_url:
            issues.append("Missing client_url")
        if existing and not duplicate_row_number:
            action = "update"
            if existing.website_url.strip() != website_url.strip():
                issues.append(f"URL will change from {existing.website_url}")
            if (existing.carrier_name or "").strip() != carrier_name.strip():
                issues.append(f"Name will change from {(existing.carrier_name or 'blank')}")
        if issues and (
            any(issue.startswith("Missing") for issue in issues)
            or duplicate_row_number
        ):
            action = "skip"
        if password_key and not duplicate_row_number:
            seen_password_rows[password_key] = index

        preview_rows.append(
            {
                "row_number": index,
                "password": password,
                "website_url": website_url,
                "carrier_name": carrier_name,
                "action": action,
                "issues": issues,
                "existing_url": existing.website_url if existing else "",
                "existing_name": existing.carrier_name if existing else "",
            }
        )
    return preview_rows


def serialize_preview_rows(preview_rows):
    return json.dumps(preview_rows)


def deserialize_preview_rows(raw_value):
    loaded = json.loads(raw_value)
    if not isinstance(loaded, list):
        raise ValueError("Invalid preview payload.")
    return loaded



from fastapi import Query, Form, UploadFile, File, Body, Depends, HTTPException
from fastapi.responses import Response
from typing import Optional
from sqlalchemy.future import select
from sqlalchemy.exc import IntegrityError

@app.get("/")
async def index(
    request: Request,
    carrier_id: Optional[str] = Query(None),
    tab: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_async_session),
):
    mode = "staff"  # Placeholder for get_mode()

    # Fetch all carriers, newest first
    result = await session.execute(select(Carrier).order_by(Carrier.date_created.desc()))
    carriers = result.scalars().all()

    # Fetch all speakeasy sites, newest updated first
    speakeasy_sites = []
    if mode == "staff":
        result = await session.execute(
            select(SpeakeasyCarrier).order_by(SpeakeasyCarrier.date_updated.desc(), SpeakeasyCarrier.id.desc())
        )
        speakeasy_sites = result.scalars().all()

    carrier = None
    if carrier_id:
        result = await session.execute(select(Carrier).where(Carrier.carrier_id == carrier_id))
        carrier = result.scalar_one_or_none()
        if carrier:
            carrier_id = str(carrier.carrier_id)

    active_tab = tab
    if not active_tab:
        if carrier_id and carrier:
            active_tab = "internal_appraisal" if mode == "staff" else "client_proposal"
        else:
            active_tab = "input"

    if active_tab in ("internal_appraisal", "email_export") and mode == "client":
        raise HTTPException(status_code=403, detail="Forbidden")

    carrier_fetched_pages = []
    if carrier and getattr(carrier, "fetched_pages", None):
        try:
            carrier_fetched_pages = json.loads(carrier.fetched_pages)
        except Exception:
            carrier_fetched_pages = []

    gamma_result = None  # Placeholder for session.pop("gamma_result", None)

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "mode": mode,
            "carriers": carriers,
            "carrier": carrier,
            "active_tab": active_tab,
            "carrier_id": carrier_id,
            "carrier_fetched_pages": carrier_fetched_pages,
            "speakeasy_sites": speakeasy_sites,
            "import_preview_rows": None,
            "gamma_result": gamma_result,
        },
    )



# TODO: Implement set_mode as a FastAPI POST endpoint with async session logic

@app.post("/site-manager")
async def site_manager_save(
    site_id: str = Form(None),
    password: str = Form(...),
    carrier_name: str = Form(...),
    website_url: str = Form(...),
    is_active: bool = Form(False),
    session: AsyncSession = Depends(get_async_session),
):
    # TODO: Add session-based staff check if needed
    # Validate input
    if not password or not website_url:
        return RedirectResponse("/?tab=site_manager&error=missing_fields", status_code=303)

    # Check for duplicate password
    stmt = select(SpeakeasyCarrier).where(SpeakeasyCarrier.password == password)
    if site_id:
        stmt = stmt.where(SpeakeasyCarrier.id != int(site_id))
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing:
        return RedirectResponse("/?tab=site_manager&error=duplicate_password", status_code=303)

    if site_id:
        result = await session.execute(select(SpeakeasyCarrier).where(SpeakeasyCarrier.id == int(site_id)))
        site = result.scalar_one_or_none()
        if not site:
            return RedirectResponse("/?tab=site_manager&error=not_found", status_code=303)
    else:
        site = SpeakeasyCarrier()
        session.add(site)

    site.password = password
    site.carrier_name = carrier_name
    site.website_url = website_url
    site.is_active = is_active

    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        return RedirectResponse("/?tab=site_manager&error=integrity", status_code=303)

    return RedirectResponse("/?tab=site_manager&success=1", status_code=303)
    if not website_url.startswith(("http://", "https://")):
        website_url = "https://" + website_url

    original_form = request.form.to_dict(flat=True)
    original_form.update(
        {
            "website_url": website_url,
            "company_name": (match.get("carrier_name") or "").strip()
            or original_form.get("company_name", "").strip(),
        }
    )

    with app.test_request_context("/generate", method="POST", data=original_form):
        session["mode"] = get_mode()
        return generate()

    # ...existing code...

@app.post("/site-manager/{site_id}/delete")
async def site_manager_delete(site_id: int, session: AsyncSession = Depends(get_async_session)):
    # TODO: Add session-based staff check if needed
    result = await session.execute(select(SpeakeasyCarrier).where(SpeakeasyCarrier.id == site_id))
    site = result.scalar_one_or_none()
    if not site:
        return RedirectResponse("/?tab=site_manager&error=not_found", status_code=303)
    await session.delete(site)
    await session.commit()
    return RedirectResponse("/?tab=site_manager&deleted=1", status_code=303)

@app.post("/site-manager/import")
async def site_manager_import(
    site_manager_file: UploadFile = File(...),
    session: AsyncSession = Depends(get_async_session),
):
    # TODO: Parse uploaded file and preview rows (async)
    # Example: rows = await parse_site_manager_upload(site_manager_file)
    # TODO: Optionally store preview in DB or session
    return RedirectResponse("/?tab=site_manager&import=preview", status_code=303)




@app.post("/site-manager/import/confirm")
async def site_manager_import_confirm(
    import_preview_payload: str = Form(...),
    session: AsyncSession = Depends(get_async_session),
):
    # TODO: Parse preview payload and perform async DB import
    # Example: rows = deserialize_preview_rows(import_preview_payload)
    # for row in rows: ... (insert/update with await session)
    await session.commit()
    return RedirectResponse("/?tab=site_manager&import=done", status_code=303)

@app.get("/site-manager/template.csv")
async def site_manager_template():
    # TODO: Replace with async DB logic
    template_content = "password,client_url,client_name\nexample123,https://example.com/careers,Example Carrier\n"
    return Response(
        content=template_content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=site_manager_template.csv"}
    )

import asyncio
from gamma_client import generate_gamma_deck

@app.post("/gamma-generate")
async def gamma_generate(
    deck_text: str = Body(...),
    session: AsyncSession = Depends(get_async_session),
):
    # Retry logic for endpoint timeout/recall until successful or max retries
    MAX_RETRIES = 5
    RETRY_DELAY = 5  # seconds
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            # 60s timeout per attempt
            result = await asyncio.wait_for(generate_gamma_deck(deck_text), timeout=60)
            if result.get("status") == "complete":
                return JSONResponse({"ok": True, "result": result})
            elif result.get("status") == "credits_exhausted":
                return JSONResponse({"ok": False, "error": result.get("error_message", "Credits exhausted")}, status_code=429)
            # If failed, retry unless last attempt
            if attempt == MAX_RETRIES:
                return JSONResponse({"ok": False, "error": result.get("error_message", "Generation failed")}, status_code=500)
        except asyncio.TimeoutError:
            if attempt == MAX_RETRIES:
                return JSONResponse({"ok": False, "error": "Gamma generation timed out after multiple attempts."}, status_code=504)
        except Exception as exc:
            if attempt == MAX_RETRIES:
                return JSONResponse({"ok": False, "error": f"Unexpected error: {exc}"}, status_code=500)
        await asyncio.sleep(RETRY_DELAY)
    # Should not reach here
    return JSONResponse({"ok": False, "error": "Unknown error in gamma generation."}, status_code=500)


# Manual paste endpoint (async)
@app.post("/manual-paste")
async def manual_paste(
    carrier_id: str = Form(...),
    pasted_content: str = Form(...),
    paste_origin: str = Form("failure"),
    session: AsyncSession = Depends(get_async_session),
):
    # TODO: Add session-based staff check if needed
    result = await session.execute(select(Carrier).where(Carrier.carrier_id == carrier_id))
    carrier = result.scalar_one_or_none()
    if not carrier:
        return RedirectResponse("/?tab=internal_appraisal&error=not_found", status_code=303)
    carrier.fetched_site_content = pasted_content
    carrier.fetch_status = "manual_paste"
    carrier.fetch_error_message = ""
    carrier.content_source = (
        "manual_override" if paste_origin == "override" else "manual_after_failure"
    )
    await session.commit()
    # TODO: Call run_appraisal_chain async version if available
    return RedirectResponse(f"/?carrier_id={carrier_id}&tab=internal_appraisal", status_code=303)

# Internal appraisal direct endpoint (async)
@app.get("/internal-appraisal")
async def internal_appraisal_direct(
    carrier_id: str = Query(...),
    session: AsyncSession = Depends(get_async_session),
):
    # TODO: Add session-based staff check if needed
    # Optionally validate carrier exists
    result = await session.execute(select(Carrier).where(Carrier.carrier_id == carrier_id))
    carrier = result.scalar_one_or_none()
    if not carrier:
        return RedirectResponse("/?tab=internal_appraisal&error=not_found", status_code=303)
    return RedirectResponse(f"/?tab=internal_appraisal&carrier_id={carrier_id}", status_code=303)

# Regenerate snapshot endpoint (async)
@app.post("/regenerate-snapshot/{carrier_id}")
async def regenerate_snapshot(
    carrier_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    # TODO: Add session-based staff check if needed
    result = await session.execute(select(Carrier).where(Carrier.carrier_id == carrier_id))
    carrier = result.scalar_one_or_none()
    if not carrier:
        return RedirectResponse("/?tab=package_snapshot&error=not_found", status_code=303)
    # TODO: Call regenerate_snapshot_only async version if available
    return RedirectResponse(f"/?tab=package_snapshot&carrier_id={carrier_id}", status_code=303)

# Error handler example (FastAPI handles HTTPException by default)
