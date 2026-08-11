from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required

from app.extensions import db
from app.models import Alerte

alerts_bp = Blueprint("alerts", __name__, url_prefix="/alertes")


@alerts_bp.route("/")
@login_required
def liste():
    statut = request.args.get("statut", "").strip()
    niveau = request.args.get("niveau", "").strip()

    query = Alerte.query
    if statut:
        query = query.filter(Alerte.statut == statut)
    if niveau:
        query = query.filter(Alerte.niveau == niveau)

    page = request.args.get("page", 1, type=int)
    pagination = query.order_by(Alerte.date_alerte.desc()).paginate(page=page, per_page=15, error_out=False)

    return render_template(
        "alerts/list.html", pagination=pagination, alertes=pagination.items,
        statut=statut, niveau=niveau,
    )


@alerts_bp.route("/<int:alerte_id>/statut", methods=["POST"])
@login_required
def changer_statut(alerte_id):
    alerte = Alerte.query.get_or_404(alerte_id)
    nouveau_statut = request.form.get("statut", "vue")
    alerte.modifierStatut(nouveau_statut)
    flash("Statut de l'alerte mis à jour.", "success")
    return redirect(url_for("alerts.liste"))
