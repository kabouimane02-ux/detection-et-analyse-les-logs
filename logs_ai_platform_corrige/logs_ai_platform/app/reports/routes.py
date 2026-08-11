from flask import Blueprint, render_template, send_file, request
from flask_login import login_required

from app.models import Log
from app.reports.generators import generer_csv, generer_excel, generer_pdf

reports_bp = Blueprint("reports", __name__, url_prefix="/rapports")


def _logs_filtres():
    niveau = request.args.get("niveau", "").strip()
    query = Log.query
    if niveau:
        query = query.filter(Log.niveau == niveau)
    return query.order_by(Log.date_import.desc()).limit(1000).all()


@reports_bp.route("/")
@login_required
def index():
    return render_template("reports/index.html")


@reports_bp.route("/export/csv")
@login_required
def export_csv():
    logs = _logs_filtres()
    buffer = generer_csv(logs)
    return send_file(
        buffer, mimetype="text/csv", as_attachment=True,
        download_name="rapport_logs.csv",
    )


@reports_bp.route("/export/excel")
@login_required
def export_excel():
    logs = _logs_filtres()
    buffer = generer_excel(logs)
    return send_file(
        buffer,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="rapport_logs.xlsx",
    )


@reports_bp.route("/export/pdf")
@login_required
def export_pdf():
    logs = _logs_filtres()
    buffer = generer_pdf(logs)
    return send_file(
        buffer, mimetype="application/pdf", as_attachment=True,
        download_name="rapport_logs.pdf",
    )
