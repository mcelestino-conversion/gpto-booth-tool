
from models import SpeakeasyCarrier
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

async def lookup_speakeasy_password(password: str, session: AsyncSession):
    normalized_password = (password or "").strip()
    if not normalized_password:
        return None

    stmt = select(SpeakeasyCarrier).where(
        SpeakeasyCarrier.is_active.is_(True),
        func.lower(func.trim(SpeakeasyCarrier.password)) == normalized_password.lower(),
    )
    result = await session.execute(stmt)
    match = result.scalar_one_or_none()

    if not match:
        return None

    return {
        "url": (match.website_url or "").strip(),
        "carrier_name": (match.carrier_name or "").strip(),
    }
