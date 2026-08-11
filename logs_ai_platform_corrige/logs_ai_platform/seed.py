"""
Script d'initialisation : crée un compte Administrateur et un compte Analyste
par défaut (à exécuter une seule fois après le premier démarrage).

Usage :
    docker compose exec web python seed.py
"""
from app import create_app
from app.extensions import db
from app.models import Utilisateur

app = create_app()

with app.app_context():
    if not Utilisateur.query.filter_by(email="admin@logsai.com").first():
        admin = Utilisateur(nom="Administrateur", email="admin@logsai.com", role="admin")
        admin.set_password("Admin123!")
        db.session.add(admin)
        print("✔ Compte administrateur créé : admin@logsai.com / Admin123!")
    else:
        print("… Compte administrateur déjà existant.")

    if not Utilisateur.query.filter_by(email="analyste@logsai.com").first():
        analyste = Utilisateur(nom="Analyste Démo", email="analyste@logsai.com", role="analyste")
        analyste.set_password("Analyste123!")
        db.session.add(analyste)
        print("✔ Compte analyste créé : analyste@logsai.com / Analyste123!")
    else:
        print("… Compte analyste déjà existant.")

    db.session.commit()
    print("Initialisation terminée.")
