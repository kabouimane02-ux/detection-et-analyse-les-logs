from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    mot_de_passe = PasswordField("Mot de passe", validators=[DataRequired()])
    se_souvenir = BooleanField("Se souvenir de moi")
    submit = SubmitField("Se connecter")


class UtilisateurForm(FlaskForm):
    nom = StringField("Nom complet", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    mot_de_passe = PasswordField(
        "Mot de passe",
        validators=[Length(min=0, max=128)],
        description="Laisser vide pour ne pas modifier (en édition)",
    )
    confirmer_mot_de_passe = PasswordField(
        "Confirmer le mot de passe", validators=[EqualTo("mot_de_passe", message="Les mots de passe ne correspondent pas.")]
    )
    role = SelectField("Rôle", choices=[("admin", "Administrateur"), ("analyste", "Analyste")])
    submit = SubmitField("Enregistrer")
