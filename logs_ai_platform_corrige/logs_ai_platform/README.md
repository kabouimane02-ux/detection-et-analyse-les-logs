# Plateforme de Détection et Analyse des Logs avec IA

Projet réalisé conformément au **cahier des charges** fourni (stage : *Détection et Analyse des logs avec IA*)
et à son architecture cible : Interface Web → API Flask → Module IA → MySQL → Docker.

## 1. Fonctionnalités implémentées

| Domaine | Fonctionnalités |
|---|---|
| **Authentification** | Connexion sécurisée (mot de passe haché), rôles **Administrateur** / **Analyste**, déconnexion |
| **Gestion des utilisateurs** | Création / modification / suppression / activation des comptes (Administrateur uniquement) |
| **Gestion des logs** | Import `.txt` / `.log` / `.csv` / `.json`, consultation, recherche multicritère, filtres (date, niveau, source), suppression |
| **Analyse IA** | Prétraitement, classification par niveau, détection d'anomalies (IsolationForest, scikit-learn), cause probable + recommandation (moteur de règles) |
| **Tableau de bord** | Total logs, erreurs, avertissements, alertes, graphiques Chart.js (répartition par niveau/gravité, activité 7 jours), historique des analyses |
| **Alertes** | Génération automatique si anomalie de gravité moyenne/élevée, statuts (nouvelle / vue / traitée) |
| **Rapports** | Export **PDF**, **CSV**, **Excel** |
| **Déploiement** | Docker Compose : `web` (Flask/Gunicorn) + `db` (MySQL 8) + `nginx` (reverse proxy) |

## 2. Correspondance avec les diagrammes du cahier des charges

- **Diagramme de classes** → `app/models.py` (`Utilisateur`, `Log`, `Analyse`, `Alerte`, mêmes attributs/méthodes)
- **Diagramme de cas d'utilisation** → blueprints `auth`, `logs`, `dashboard`, `alerts`, `reports` + contrôle de rôle (`admin_required`)
- **Diagramme de séquence (import et analyse)** → `app/logs/routes.py::importer()` reproduit exactement les 12 étapes (connexion → import → enregistrement log → analyse IA → résultat → enregistrement → affichage)
- **Diagramme d'activité** → `analyser_log()` + `generer_alerte_si_necessaire()` (branche Oui/Non "anomalie détectée")
- **Diagramme de déploiement** → `docker-compose.yml` (Nginx → Flask API / Module IA → MySQL, tous conteneurisés)

## 3. Démarrage rapide (Docker — recommandé)

```bash
cp .env.example .env
# éditez .env si besoin (mots de passe, SECRET_KEY)

docker compose up -d --build

# Initialiser les comptes par défaut (une seule fois)
docker compose exec web python seed.py
```

Application disponible sur : **http://localhost** (via Nginx) ou **http://localhost:8000** (Flask direct).

**Comptes créés par `seed.py` :**
| Rôle | Email | Mot de passe |
|---|---|---|
| Administrateur | `admin@logsai.com` | `Admin123!` |
| Analyste | `analyste@logsai.com` | `Analyste123!` |

⚠️ Changez ces mots de passe dès la première connexion en production.

## 4. Démarrage rapide (sans Docker, développement local)

```bash
python -m venv venv
source venv/bin/activate        # Windows : venv\Scripts\activate
pip install -r requirements.txt

export USE_SQLITE=1             # bascule sur SQLite (pas besoin de MySQL en local)
export SECRET_KEY=dev-secret-key
python seed.py
python run.py
```

Application disponible sur **http://localhost:8000**.

## 5. Fichiers de test fournis

Le dossier `sample_logs/` contient 3 fichiers d'exemple (un par format supporté) pour tester
immédiatement l'import et l'analyse IA :
- `exemple_serveur_web.txt` → détecte un dépassement de timeout
- `exemple_auth.csv` → détecte une possible attaque par force brute
- `exemple_api.json` → détecte une erreur SQL

## 6. Structure du projet

```
logs_ai_platform/
├── app/
│   ├── auth/          # Authentification + gestion des utilisateurs
│   ├── logs/          # Import, consultation, recherche des logs
│   ├── ai/            # Prétraitement + détection d'anomalies (IA)
│   ├── alerts/        # Génération et gestion des alertes
│   ├── dashboard/      # Tableau de bord et statistiques
│   ├── reports/       # Export PDF / CSV / Excel
│   ├── templates/     # Vues Jinja2 (Bootstrap 5)
│   ├── static/        # CSS
│   ├── models.py      # Utilisateur, Log, Analyse, Alerte
│   ├── config.py
│   └── __init__.py    # Application factory
├── nginx/default.conf  # Reverse proxy (diagramme de déploiement)
├── sample_logs/        # Fichiers de test
├── seed.py             # Création des comptes par défaut
├── run.py              # Point d'entrée (dev)
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## 7. Technologies utilisées (conformes au cahier des charges)

- **Front-end** : HTML5, CSS3, Bootstrap 5, JavaScript, Chart.js
- **Back-end** : Python, Flask, Flask-SQLAlchemy, API REST-like (blueprints)
- **Base de données** : MySQL (PyMySQL) — SQLite en option pour le développement local
- **IA** : scikit-learn (IsolationForest), Pandas, NumPy
- **Déploiement** : Docker, Docker Compose, Nginx

## 8. Extensions possibles (non incluses dans cette première version)

Le cahier des charges mentionne également Elasticsearch/Kibana et Fluentd/Filebeat pour la
centralisation avancée des logs, ainsi que des notifications Email/Slack réelles. La plateforme
actuelle est conçue pour être facilement étendue :
- `app/alerts/notifier.py` : point d'extension pour brancher un envoi SMTP ou un webhook Slack/Teams
- Un service `log-agent` séparé peut être ajouté à `docker-compose.yml` pour la collecte automatique
  depuis d'autres conteneurs (cf. `ARCHITECTURE.md` fourni), en complément de l'import manuel déjà fonctionnel
- Elasticsearch/Kibana peuvent être ajoutés comme conteneurs additionnels pour la recherche full-text
  à grande échelle, en parallèle du stockage MySQL actuel
