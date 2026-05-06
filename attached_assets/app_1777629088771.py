import json
import os
import uuid
from datetime import datetime
from urllib.parse import urlparse

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from models import Carrier, db
from prompt_runner import run_appraisal_chain

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-me")

database_url = os.environ.get("DATABASE_URL", "")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_pre_ping": True,
    "pool_recycle": 300,
}

db.init_app(app)


def get_mode():
    return session.get("mode", "staff")


@app.route("/")
def index():
    mode = get_mode()
    carrier_id = request.args.get("carrier_id")
    active_tab = request.args.get("tab", "input")

    if active_tab == "internal_appraisal" and mode == "client":
        abort(403)

    carriers = (
        Carrier.query.order_by(Carrier.date_created.desc()).all()
    )

    carrier = None
    if carrier_id:
        carrier = db.session.get(Carrier, carrier_id)
        if carrier:
            carrier_id = str(carrier.carrier_id)
    if carrier is None and carriers:
        carrier = carriers[0]
        carrier_id = str(carrier.carrier_id) if carrier else None

    carrier_fetched_pages = []
    if carrier and carrier.fetched_pages:
        try:
            carrier_fetched_pages = json.loads(carrier.fetched_pages)
        except Exception:
            carrier_fetched_pages = []

    return render_template(
        "index.html",
        mode=mode,
        carriers=carriers,
        carrier=carrier,
        active_tab=active_tab,
        carrier_id=carrier_id,
        carrier_fetched_pages=carrier_fetched_pages,
    )


@app.route("/set-mode", methods=["POST"])
def set_mode():
    mode = request.form.get("mode", "staff")
    if mode not in ("staff", "client"):
        mode = "staff"
    session["mode"] = mode
    referrer = request.referrer or url_for("index")
    if mode == "client" and "tab=internal_appraisal" in referrer:
        referrer = url_for("index")
    return redirect(referrer)


@app.route("/generate", methods=["POST"])
def generate():
    website_url = request.form.get("website_url", "").strip()
    if not website_url:
        flash("Carrier URL is required.", "error")
        return redirect(url_for("index"))
    if not website_url.startswith(("http://", "https://")):
        website_url = "https://" + website_url

    try:
        parsed = urlparse(website_url)
        domain = parsed.netloc or website_url
    except Exception:
        domain = website_url

    new_id = str(uuid.uuid4())

    carrier = Carrier(
        carrier_id=new_id,
        company_name=request.form.get("company_name", "").strip(),
        website_url=website_url,
        domain=domain,
        date_created=datetime.utcnow(),
        recruiting_focus=request.form.get("recruiting_focus", "").strip(),
        audience_type=request.form.get("audience_type", "").strip(),
        geography=request.form.get("geography", "").strip(),
        notes=request.form.get("notes", "").strip(),
        appraisal_status="pending",
        proposal_status="pending",
        deck_status="pending",
    )
    db.session.add(carrier)
    db.session.commit()

    run_appraisal_chain(new_id)

    mode = get_mode()
    if mode == "client":
        tab = "client_proposal"
    else:
        tab = "internal_appraisal"

    return redirect(url_for("index", carrier_id=new_id, tab=tab))


@app.route("/manual-paste", methods=["POST"])
def manual_paste():
    if get_mode() == "client":
        abort(403)
    carrier_id = request.form.get("carrier_id", "").strip()
    pasted_content = request.form.get("pasted_content", "").strip()
    paste_origin = request.form.get("paste_origin", "failure")

    if not carrier_id:
        abort(400)
    carrier = db.session.get(Carrier, carrier_id)
    if not carrier:
        abort(404)

    carrier.fetched_site_content = pasted_content
    carrier.fetch_status = "manual_paste"
    carrier.fetch_error_message = ""
    carrier.content_source = (
        "manual_override" if paste_origin == "override" else "manual_after_failure"
    )
    db.session.commit()

    run_appraisal_chain(carrier_id, skip_fetch=True)

    return redirect(url_for("index", carrier_id=carrier_id, tab="internal_appraisal"))


@app.route("/internal-appraisal")
def internal_appraisal_direct():
    if get_mode() == "client":
        abort(403)
    carrier_id = request.args.get("carrier_id")
    return redirect(url_for("index", tab="internal_appraisal", carrier_id=carrier_id))


@app.route("/regenerate-snapshot/<carrier_id>", methods=["POST"])
def regenerate_snapshot(carrier_id):
    if get_mode() == "client":
        abort(403)

    carrier = db.session.get(Carrier, carrier_id)
    if not carrier:
        abort(404)

    from prompt_runner import regenerate_snapshot_only
    regenerate_snapshot_only(carrier_id)

    return redirect(url_for("index", carrier_id=carrier_id, tab="package_snapshot"))


@app.errorhandler(403)
def forbidden(e):
    return render_template("403.html"), 403


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
