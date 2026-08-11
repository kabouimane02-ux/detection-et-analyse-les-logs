#!/bin/sh
# ---------------------------------------------------------------------------
# Point d'entrée du conteneur "web".
# - db.create_all() est déjà appelé dans app/__init__.py::create_app(), donc
#   les tables sont créées automatiquement au premier démarrage.
# - On exécute en plus seed.py (idempotent : il vérifie l'existence des
#   comptes avant de les créer) pour éviter l'étape manuelle
#   "docker compose exec web python seed.py" décrite dans le README.
# ---------------------------------------------------------------------------
set -e

echo "==> Initialisation des comptes par défaut (admin / analyste)..."
python seed.py || echo "!! seed.py a échoué (la base n'est peut-être pas encore prête) : l'application démarre quand même."

echo "==> Démarrage : $*"
exec "$@"
