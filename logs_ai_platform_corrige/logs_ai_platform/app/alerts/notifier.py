"""
Notificateur d'alertes (section 6A du schéma : "Génération d'alerte -> Envoi d'alertes
en temps réel (Email, Slack, etc.)").

Par défaut, les notifications sont journalisées côté serveur et stockées en base
(table Alerte). Le mécanisme est volontairement extensible : brancher ici un envoi
SMTP réel ou un webhook Slack/Teams en production.
"""
import logging
from app.extensions import db
from app.models import Alerte

logger = logging.getLogger("logs_ai.alertes")

SEUIL_GRAVITE_ALERTE = {"faible": False, "moyenne": True, "élevée": True}


def generer_alerte_si_necessaire(analyse):
    """Crée une Alerte en base si l'analyse a détecté une anomalie significative,
    puis déclenche la notification (email/Slack/console)."""
    if not analyse.anomalie_detectee:
        return None
    if not SEUIL_GRAVITE_ALERTE.get(analyse.gravite, False):
        return None

    description = f"{analyse.cause_probable} — {analyse.recommandation}"
    alerte = Alerte(
        niveau=analyse.gravite,
        description=description,
        statut="nouvelle",
        analyse_id=analyse.id,
    )
    db.session.add(alerte)
    db.session.commit()

    _notifier(alerte)
    return alerte


def _notifier(alerte):
    """Point d'extension pour les canaux réels (Email / Slack / Webhook)."""
    message = f"[ALERTE {alerte.niveau.upper()}] {alerte.description}"
    logger.warning(message)
    # TODO (extension possible) : envoi SMTP via flask-mail, ou POST vers un webhook Slack.
    return message
