from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Carrier(db.Model):
    __tablename__ = "carriers"

    carrier_id = db.Column(db.String(36), primary_key=True)
    company_name = db.Column(db.Text)
    website_url = db.Column(db.Text, nullable=False)
    domain = db.Column(db.Text)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)

    recruiting_focus = db.Column(db.Text)
    audience_type = db.Column(db.Text)
    geography = db.Column(db.Text)
    notes = db.Column(db.Text)

    appraisal_status = db.Column(db.Text, default="pending")
    appraisal_text = db.Column(db.Text)
    score_total = db.Column(db.Integer)
    technical_score = db.Column(db.Integer)
    ai_search_score = db.Column(db.Integer)
    intent_score = db.Column(db.Integer)
    authority_score = db.Column(db.Integer)
    growth_score = db.Column(db.Integer)

    proposal_status = db.Column(db.Text, default="pending")
    proposal_text = db.Column(db.Text)
    intervention_label = db.Column(db.Text)

    deck_status = db.Column(db.Text, default="pending")
    deck_text = db.Column(db.Text)
    slide_count = db.Column(db.Integer)
    gamma_generation_id = db.Column(db.Text)
    gamma_deck_url = db.Column(db.Text)
    gamma_pdf_url = db.Column(db.Text)
    gamma_status = db.Column(db.Text)
    snapshot_html = db.Column(db.Text)
    snapshot_status = db.Column(db.Text)

    teaser_subject_1 = db.Column(db.Text)
    teaser_subject_2 = db.Column(db.Text)
    teaser_hook = db.Column(db.Text)
    teaser_observation = db.Column(db.Text)
    teaser_cta = db.Column(db.Text)
    followup_email_body = db.Column(db.Text)

    booth_target = db.Column(db.Boolean, default=False)
    followup_sent = db.Column(db.Boolean, default=False)
    priority_tier = db.Column(db.Text)

    fetched_site_content = db.Column(db.Text)
    fetch_status = db.Column(db.Text)
    fetched_pages = db.Column(db.Text)
    fetch_error_message = db.Column(db.Text)
    content_source = db.Column(db.Text)
