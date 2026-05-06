
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime
from datetime import datetime

# Async SQLAlchemy setup
DATABASE_URL = "postgresql+asyncpg://myuser:mypassword@localhost/mydatabase"  # Use real credentials in production
engine = create_async_engine(DATABASE_URL, echo=True, future=True)
AsyncSessionLocal = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
Base = declarative_base()


class Carrier(Base):
    __tablename__ = "carriers"

    carrier_id = Column(String(36), primary_key=True)
    company_name = Column(Text)
    website_url = Column(Text, nullable=False)
    domain = Column(Text)
    date_created = Column(DateTime, default=datetime.utcnow)

    recruiting_focus = Column(Text)
    audience_type = Column(Text)
    geography = Column(Text)
    notes = Column(Text)

    appraisal_status = Column(Text, default="pending")
    appraisal_text = Column(Text)
    score_total = Column(Integer)
    technical_score = Column(Integer)
    ai_search_score = Column(Integer)
    intent_score = Column(Integer)
    authority_score = Column(Integer)
    growth_score = Column(Integer)

    proposal_status = Column(Text, default="pending")
    proposal_text = Column(Text)
    intervention_label = Column(Text)

    deck_status = Column(Text, default="pending")
    deck_text = Column(Text)
    slide_count = Column(Integer)
    gamma_generation_id = Column(Text)
    gamma_deck_url = Column(Text)
    gamma_pdf_url = Column(Text)
    gamma_status = Column(Text)
    snapshot_html = Column(Text)
    snapshot_status = Column(Text)

    teaser_subject_1 = Column(Text)
    teaser_subject_2 = Column(Text)
    teaser_hook = Column(Text)
    teaser_observation = Column(Text)
    teaser_cta = Column(Text)
    followup_email_body = Column(Text)

    booth_target = Column(Boolean, default=False)
    followup_sent = Column(Boolean, default=False)
    priority_tier = Column(Text)

    fetched_site_content = Column(Text)
    fetch_status = Column(Text)
    fetched_pages = Column(Text)
    fetch_error_message = Column(Text)
    content_source = Column(Text)


class SpeakeasyCarrier(Base):
    __tablename__ = "speakeasy_carriers"

    id = Column(Integer, primary_key=True)
    password = Column(Text, nullable=False, unique=True)
    carrier_name = Column(Text)
    website_url = Column(Text, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    metadata_json = Column("metadata", Text)
    date_created = Column(DateTime, default=datetime.utcnow, nullable=False)
    date_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
