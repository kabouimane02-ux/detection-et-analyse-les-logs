from datetime import datetime, timedelta
from flask import Blueprint, render_template, jsonify
from flask_login import login_required
from sqlalchemy import func

from app.extensions import db
from app.models import Log, Analyse, Alerte

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@login_required
def index():
    total_logs = Log.query.count()
    total_erreurs = Log.query.filter(Log.niveau.in_(("error", "critical"))).count()
    total_avertissements = Log.query.filter(Log.niveau == "warning").count()
    total_anomalies = Analyse.query.filter_by(anomalie_detectee=True).count()
    alertes_nouvelles = Alerte.query.filter_by(statut="nouvelle").count()

    repartition_niveaux = dict(
        db.session.query(Log.niveau, func.count(Log.id)).group_by(Log.niveau).all()
    )

    repartition_gravite = dict(
        db.session.query(Analyse.gravite, func.count(Analyse.id)).group_by(Analyse.gravite).all()
    )

    # Activité des 7 derniers jours (graphique en ligne / temps réel simplifié)
    aujourd_hui = datetime.utcnow().date()
    activite_7j = []
    for i in range(6, -1, -1):
        jour = aujourd_hui - timedelta(days=i)
        debut = datetime.combine(jour, datetime.min.time())
        fin = debut + timedelta(days=1)
        nb = Log.query.filter(Log.date_import >= debut, Log.date_import < fin).count()
        activite_7j.append({"jour": jour.strftime("%d/%m"), "nombre": nb})

    dernieres_analyses = Analyse.query.order_by(Analyse.date_analyse.desc()).limit(10).all()

    return render_template(
        "dashboard/index.html",
        total_logs=total_logs,
        total_erreurs=total_erreurs,
        total_avertissements=total_avertissements,
        total_anomalies=total_anomalies,
        alertes_nouvelles=alertes_nouvelles,
        repartition_niveaux=repartition_niveaux,
        repartition_gravite=repartition_gravite,
        activite_7j=activite_7j,
        dernieres_analyses=dernieres_analyses,
    )
