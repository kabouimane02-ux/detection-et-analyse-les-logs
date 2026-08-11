"""
Modèles de données - correspond exactement au diagramme de classes du cahier des charges :
Utilisateur (1..*) --- Log (1..*) --- Analyse (1..*) --- Alerte
"""
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class Utilisateur(db.Model, UserMixin):
    __tablename__ = "utilisateurs"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    mot_de_passe = db.Column(db.String(255), nullable=False)
    # role: 'admin' (Administrateur) ou 'analyste' (Analyste) - cf. section 6 du cahier des charges
    role = db.Column(db.String(20), nullable=False, default="analyste")
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
    actif = db.Column(db.Boolean, default=True)

    logs = db.relationship("Log", backref="importe_par", lazy="dynamic", cascade="all, delete-orphan")

    def set_password(self, mot_de_passe_clair):
        self.mot_de_passe = generate_password_hash(mot_de_passe_clair)

    def check_password(self, mot_de_passe_clair):
        return check_password_hash(self.mot_de_passe, mot_de_passe_clair)

    def se_connecter(self):
        """Correspond à seConnecter() du diagramme de classes (logique gérée par Flask-Login)."""
        return True

    def se_deconnecter(self):
        """Correspond à seDeconnecter() du diagramme de classes."""
        return True

    @property
    def is_admin(self):
        return self.role == "admin"

    def __repr__(self):
        return f"<Utilisateur {self.email} ({self.role})>"


class Log(db.Model):
    __tablename__ = "logs"

    id = db.Column(db.Integer, primary_key=True)
    nom_fichier = db.Column(db.String(255), nullable=False)
    source = db.Column(db.String(120), nullable=True)  # ex: serveur web, base de données, réseau...
    date_import = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    contenu = db.Column(db.Text, nullable=False)
    niveau = db.Column(db.String(20), default="info")  # info, warning, error, critical
    format_fichier = db.Column(db.String(10))  # txt, csv, json

    utilisateur_id = db.Column(db.Integer, db.ForeignKey("utilisateurs.id"), nullable=False)
    analyses = db.relationship("Analyse", backref="log", lazy="dynamic", cascade="all, delete-orphan")

    def importer(self):
        """Correspond à importer() du diagramme de classes."""
        db.session.add(self)
        db.session.commit()

    def consulter(self):
        return self.contenu

    def supprimer(self):
        db.session.delete(self)
        db.session.commit()

    def __repr__(self):
        return f"<Log {self.nom_fichier} niveau={self.niveau}>"


class Analyse(db.Model):
    __tablename__ = "analyses"

    id = db.Column(db.Integer, primary_key=True)
    date_analyse = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    resultat = db.Column(db.Text)  # texte structuré : cause probable + recommandation
    score_anomalie = db.Column(db.Float, default=0.0)
    anomalie_detectee = db.Column(db.Boolean, default=False)
    gravite = db.Column(db.String(20), default="faible")  # faible, moyenne, élevée
    cause_probable = db.Column(db.String(255))
    recommandation = db.Column(db.String(255))

    log_id = db.Column(db.Integer, db.ForeignKey("logs.id"), nullable=False)
    alertes = db.relationship("Alerte", backref="analyse", lazy="dynamic", cascade="all, delete-orphan")

    def analyser(self):
        """Correspond à analyser() du diagramme de classes - déclenché par app.ai.detector."""
        pass

    def obtenirResultat(self):
        return self.resultat

    def __repr__(self):
        return f"<Analyse {self.id} anomalie={self.anomalie_detectee}>"


class Alerte(db.Model):
    __tablename__ = "alertes"

    id = db.Column(db.Integer, primary_key=True)
    niveau = db.Column(db.String(20), default="moyenne")  # faible, moyenne, élevée / critique
    description = db.Column(db.String(500))
    date_alerte = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    statut = db.Column(db.String(20), default="nouvelle")  # nouvelle, vue, traitee

    analyse_id = db.Column(db.Integer, db.ForeignKey("analyses.id"), nullable=False)

    def creerAlerte(self):
        db.session.add(self)
        db.session.commit()

    def modifierStatut(self, nouveau_statut):
        self.statut = nouveau_statut
        db.session.commit()

    def __repr__(self):
        return f"<Alerte {self.id} niveau={self.niveau} statut={self.statut}>"
