from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_user, logout_user, login_required, current_user

from app.extensions import db
from app.models import Utilisateur
from app.auth.forms import LoginForm, UtilisateurForm

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def admin_required(f):
    """Restriction des routes à l'Administrateur (cf. gestion des rôles - section 4.1)."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return wrapper


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        utilisateur = Utilisateur.query.filter_by(email=form.email.data.lower().strip()).first()
        if utilisateur and utilisateur.actif and utilisateur.check_password(form.mot_de_passe.data):
            login_user(utilisateur, remember=form.se_souvenir.data)
            utilisateur.se_connecter()
            flash(f"Bienvenue {utilisateur.nom} !", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard.index"))
        flash("Email ou mot de passe incorrect, ou compte désactivé.", "danger")
    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    current_user.se_deconnecter()
    logout_user()
    flash("Vous avez été déconnecté.", "info")
    return redirect(url_for("auth.login"))


# ---------------------------------------------------------------------------
# Gestion des utilisateurs (réservée à l'Administrateur)
# ---------------------------------------------------------------------------

@auth_bp.route("/utilisateurs")
@login_required
@admin_required
def liste_utilisateurs():
    utilisateurs = Utilisateur.query.order_by(Utilisateur.date_creation.desc()).all()
    return render_template("users/list.html", utilisateurs=utilisateurs)


@auth_bp.route("/utilisateurs/nouveau", methods=["GET", "POST"])
@login_required
@admin_required
def creer_utilisateur():
    form = UtilisateurForm()
    if form.validate_on_submit():
        if Utilisateur.query.filter_by(email=form.email.data.lower().strip()).first():
            flash("Un utilisateur avec cet email existe déjà.", "danger")
        elif not form.mot_de_passe.data:
            flash("Le mot de passe est obligatoire à la création.", "danger")
        else:
            utilisateur = Utilisateur(
                nom=form.nom.data.strip(),
                email=form.email.data.lower().strip(),
                role=form.role.data,
            )
            utilisateur.set_password(form.mot_de_passe.data)
            db.session.add(utilisateur)
            db.session.commit()
            flash("Utilisateur créé avec succès.", "success")
            return redirect(url_for("auth.liste_utilisateurs"))
    return render_template("users/form.html", form=form, titre="Nouvel utilisateur")


@auth_bp.route("/utilisateurs/<int:utilisateur_id>/modifier", methods=["GET", "POST"])
@login_required
@admin_required
def modifier_utilisateur(utilisateur_id):
    utilisateur = Utilisateur.query.get_or_404(utilisateur_id)
    form = UtilisateurForm(obj=utilisateur)
    if request.method == "GET":
        form.mot_de_passe.data = ""
        form.confirmer_mot_de_passe.data = ""
    if form.validate_on_submit():
        utilisateur.nom = form.nom.data.strip()
        utilisateur.email = form.email.data.lower().strip()
        utilisateur.role = form.role.data
        if form.mot_de_passe.data:
            utilisateur.set_password(form.mot_de_passe.data)
        db.session.commit()
        flash("Utilisateur mis à jour.", "success")
        return redirect(url_for("auth.liste_utilisateurs"))
    return render_template("users/form.html", form=form, titre="Modifier l'utilisateur")


@auth_bp.route("/utilisateurs/<int:utilisateur_id>/supprimer", methods=["POST"])
@login_required
@admin_required
def supprimer_utilisateur(utilisateur_id):
    if utilisateur_id == current_user.id:
        flash("Vous ne pouvez pas supprimer votre propre compte.", "danger")
        return redirect(url_for("auth.liste_utilisateurs"))
    utilisateur = Utilisateur.query.get_or_404(utilisateur_id)
    db.session.delete(utilisateur)
    db.session.commit()
    flash("Utilisateur supprimé.", "info")
    return redirect(url_for("auth.liste_utilisateurs"))


@auth_bp.route("/utilisateurs/<int:utilisateur_id>/toggle-actif", methods=["POST"])
@login_required
@admin_required
def toggle_actif(utilisateur_id):
    utilisateur = Utilisateur.query.get_or_404(utilisateur_id)
    utilisateur.actif = not utilisateur.actif
    db.session.commit()
    flash("Statut du compte mis à jour.", "info")
    return redirect(url_for("auth.liste_utilisateurs"))
