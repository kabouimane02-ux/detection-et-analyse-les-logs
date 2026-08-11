import os
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import (
    Blueprint, render_template, redirect, url_for, flash, request,
    current_app, abort, send_from_directory
)
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Log, Analyse
from app.ai.detector import analyser_log
from app.alerts.notifier import generer_alerte_si_necessaire

logs_bp = Blueprint("logs", __name__, url_prefix="/logs")


def _extension_autorisee(nom_fichier):
    return "." in nom_fichier and nom_fichier.rsplit(".", 1)[1].lower() in current_app.config["ALLOWED_EXTENSIONS"]


@logs_bp.route("/importer", methods=["GET", "POST"])
@login_required
def importer():
    if request.method == "POST":
        fichier = request.files.get("fichier")
        source = request.form.get("source", "").strip() or "non spécifiée"

        if not fichier or fichier.filename == "":
            flash("Veuillez sélectionner un fichier à importer.", "danger")
            return redirect(url_for("logs.importer"))

        if not _extension_autorisee(fichier.filename):
            flash("Format non supporté. Formats acceptés : txt, log, csv, json.", "danger")
            return redirect(url_for("logs.importer"))

        nom_fichier = secure_filename(fichier.filename)
        format_fichier = nom_fichier.rsplit(".", 1)[1].lower()
        contenu_bytes = fichier.read()
        try:
            contenu = contenu_bytes.decode("utf-8")
        except UnicodeDecodeError:
            contenu = contenu_bytes.decode("latin-1", errors="ignore")

        # 1. Enregistrement du log (importer() - diagramme de séquence étape 5/6)
        log = Log(
            nom_fichier=nom_fichier,
            source=source,
            contenu=contenu,
            format_fichier=format_fichier,
            niveau="info",
            utilisateur_id=current_user.id,
        )
        db.session.add(log)
        db.session.commit()

        # Sauvegarde physique optionnelle du fichier brut
        chemin = os.path.join(current_app.config["UPLOAD_FOLDER"], f"{log.id}_{nom_fichier}")
        try:
            with open(chemin, "wb") as f:
                f.write(contenu_bytes)
        except OSError:
            pass  # non bloquant : le contenu est déjà en base

        # 2. Lancer l'analyse IA (diagramme de séquence étapes 7/8/9/10)
        resultat = analyser_log(
            contenu, format_fichier, source_defaut=source,
            contamination=current_app.config["ANOMALY_CONTAMINATION"],
            use_ollama=current_app.config.get("USE_OLLAMA", False),
            ollama_model=current_app.config.get("OLLAMA_MODEL", "llama2"),
            ollama_timeout=current_app.config.get("OLLAMA_TIMEOUT", 30),
            ollama_path=current_app.config.get("OLLAMA_PATH"),
        )

        log.niveau = resultat["niveau_dominant"]

        analyse = Analyse(
            resultat=resultat["resultat"],
            score_anomalie=resultat["score_anomalie"],
            anomalie_detectee=resultat["anomalie_detectee"],
            gravite=resultat["gravite"],
            cause_probable=resultat["cause_probable"],
            recommandation=resultat["recommandation"],
            log_id=log.id,
        )
        db.session.add(analyse)
        db.session.commit()

        # 3. Génération d'alerte si nécessaire (diagramme d'activité)
        generer_alerte_si_necessaire(analyse)

        flash(
            f"Fichier importé et analysé : {resultat['nb_entrees']} entrée(s), "
            f"{resultat['nb_erreurs']} erreur(s), gravité {resultat['gravite']}.",
            "success" if not resultat["anomalie_detectee"] else "warning",
        )
        return redirect(url_for("logs.detail", log_id=log.id))

    return render_template("logs/import.html")


@logs_bp.route("/")
@login_required
def liste():
    q = request.args.get("q", "").strip()
    niveau = request.args.get("niveau", "").strip()
    source = request.args.get("source", "").strip()
    date_debut = request.args.get("date_debut", "").strip()
    date_fin = request.args.get("date_fin", "").strip()

    query = Log.query

    if q:
        query = query.filter(Log.contenu.ilike(f"%{q}%") | Log.nom_fichier.ilike(f"%{q}%"))
    if niveau:
        query = query.filter(Log.niveau == niveau)
    if source:
        query = query.filter(Log.source.ilike(f"%{source}%"))
    if date_debut:
        try:
            query = query.filter(Log.date_import >= datetime.strptime(date_debut, "%Y-%m-%d"))
        except ValueError:
            pass
    if date_fin:
        try:
            query = query.filter(Log.date_import <= datetime.strptime(date_fin, "%Y-%m-%d"))
        except ValueError:
            pass

    page = request.args.get("page", 1, type=int)
    pagination = query.order_by(Log.date_import.desc()).paginate(page=page, per_page=15, error_out=False)

    return render_template(
        "logs/list.html",
        pagination=pagination,
        logs=pagination.items,
        q=q, niveau=niveau, source=source, date_debut=date_debut, date_fin=date_fin,
    )


@logs_bp.route("/<int:log_id>")
@login_required
def detail(log_id):
    log = Log.query.get_or_404(log_id)
    analyses = log.analyses.order_by(Analyse.date_analyse.desc()).all()
    return render_template("logs/detail.html", log=log, analyses=analyses)


@logs_bp.route("/<int:log_id>/supprimer", methods=["POST"])
@login_required
def supprimer(log_id):
    log = Log.query.get_or_404(log_id)
    if not current_user.is_admin and log.utilisateur_id != current_user.id:
        abort(403)
    db.session.delete(log)
    db.session.commit()
    flash("Log supprimé (et archivé hors plateforme si nécessaire).", "info")
    return redirect(url_for("logs.liste"))


@logs_bp.route("/<int:log_id>/reanalyser", methods=["POST"])
@login_required
def reanalyser(log_id):
    """Relance l'analyse IA sur un log déjà importé (utile après ajustement du seuil d'anomalie)."""
    log = Log.query.get_or_404(log_id)
    resultat = analyser_log(
        log.contenu, log.format_fichier, source_defaut=log.source,
        contamination=current_app.config["ANOMALY_CONTAMINATION"],
        use_ollama=current_app.config.get("USE_OLLAMA", False),
        ollama_model=current_app.config.get("OLLAMA_MODEL", "llama2"),
        ollama_timeout=current_app.config.get("OLLAMA_TIMEOUT", 30),
        ollama_path=current_app.config.get("OLLAMA_PATH"),
    )
    log.niveau = resultat["niveau_dominant"]
    analyse = Analyse(
        resultat=resultat["resultat"],
        score_anomalie=resultat["score_anomalie"],
        anomalie_detectee=resultat["anomalie_detectee"],
        gravite=resultat["gravite"],
        cause_probable=resultat["cause_probable"],
        recommandation=resultat["recommandation"],
        log_id=log.id,
    )
    db.session.add(analyse)
    db.session.commit()
    generer_alerte_si_necessaire(analyse)
    flash("Nouvelle analyse effectuée.", "success")
    return redirect(url_for("logs.detail", log_id=log.id))
