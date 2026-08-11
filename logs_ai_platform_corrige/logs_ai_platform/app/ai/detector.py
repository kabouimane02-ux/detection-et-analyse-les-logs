"""
Module d'analyse IA : détection d'anomalies, classification et recommandations
(section 3 / 4.3 / 7 du cahier des charges - "Module IA d'analyse").

Approche :
1. Extraction de features numériques par entrée de log.
2. Détection d'anomalies non supervisée avec IsolationForest (scikit-learn).
3. Classification de la gravité et association d'une cause probable / recommandation
   par un moteur de règles basé sur les mots-clés détectés (section 4.3, 4.4 attendues).
"""
import json
import re
import shlex
import subprocess
import numpy as np
from datetime import datetime
from sklearn.ensemble import IsolationForest

from app.ai.preprocessing import pretraiter, niveau_dominant

CAUSES_RECOMMANDATIONS = [
    {
        "mots_cles": ["timeout", "délai", "timed out"],
        "cause": "Dépassement de délai (timeout) lors d'une requête ou d'une connexion",
        "recommandation": "Augmenter le délai d'attente (timeout) ou optimiser la requête / le service distant",
    },
    {
        "mots_cles": ["connection refused", "connexion refusée", "econnrefused"],
        "cause": "Service cible injoignable ou indisponible",
        "recommandation": "Vérifier que le service distant est démarré et que le réseau/pare-feu autorise la connexion",
    },
    {
        "mots_cles": ["out of memory", "oom", "mémoire insuffisante", "memoryerror"],
        "cause": "Saturation mémoire du processus ou du conteneur",
        "recommandation": "Augmenter les ressources allouées (RAM) ou corriger une fuite mémoire applicative",
    },
    {
        "mots_cles": ["unauthorized", "401", "forbidden", "403", "accès refusé"],
        "cause": "Tentative d'accès non autorisée ou droits insuffisants",
        "recommandation": "Vérifier les règles d'authentification/autorisation et surveiller une éventuelle tentative d'intrusion",
    },
    {
        "mots_cles": ["sql", "syntax error", "database", "base de données", "deadlock"],
        "cause": "Erreur au niveau de la base de données (requête, verrou ou connexion)",
        "recommandation": "Vérifier la requête SQL fautive et l'état du serveur de base de données",
    },
    {
        "mots_cles": ["disk", "espace disque", "no space left"],
        "cause": "Espace disque insuffisant",
        "recommandation": "Libérer de l'espace disque ou étendre le volume de stockage",
    },
    {
        "mots_cles": ["traceback", "exception", "stack trace", "unhandled"],
        "cause": "Exception applicative non gérée",
        "recommandation": "Consulter la pile d'appel (stack trace) et corriger le code à l'origine de l'exception",
    },
    {
        "mots_cles": ["failed login", "échec de connexion", "invalid password", "brute force"],
        "cause": "Échecs de connexion répétés, possible tentative de force brute",
        "recommandation": "Activer un verrouillage de compte temporaire et surveiller l'adresse IP source",
    },
]

DEFAULT_CAUSE = "Comportement inhabituel détecté sans cause connue identifiée par le moteur de règles"
DEFAULT_RECOMMANDATION = "Examiner manuellement le fichier de log pour confirmer la nature de l'anomalie"


def _is_ollama_available(ollama_path=None):
    command = [ollama_path, "version"] if ollama_path else ["ollama", "version"]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=5,
        )
        return completed.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def _parse_json_output(text):
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise


def _analyser_avec_ollama(entrees, model, timeout, ollama_path=None):
    if not entrees:
        return {
            "anomalie_detectee": False,
            "score_anomalie": 0.0,
            "gravite": "faible",
            "cause_probable": "Fichier vide ou illisible",
            "recommandation": "Vérifier le format et le contenu du fichier importé",
            "resultat": "Aucune entrée exploitable n'a été trouvée dans ce fichier.",
            "niveau_dominant": "info",
            "nb_entrees": 0,
            "nb_erreurs": 0,
            "nb_avertissements": 0,
        }

    exemples = [
        {
            "timestamp": e["timestamp"],
            "niveau": e["niveau"],
            "source": e["source"],
            "message": e["message"],
        }
        for e in entrees[:20]
    ]

    prompt = (
        "Tu es un agent d'analyse de logs. Reçois un objet JSON avec des exemples de logs "
        "et des statistiques. Réponds uniquement par un objet JSON valide avec les clés : "
        "anomalie_detectee, score_anomalie, gravite, cause_probable, recommandation, "
        "niveau_dominant, nb_entrees, nb_erreurs, nb_avertissements. "
        "Ne fournis pas de texte supplémentaire.\n\n"
        "CONTEXTE :\n"
        f"nb_entrees: {len(entrees)}\n"
        f"nb_erreurs: {sum(1 for e in entrees if e['niveau'] in ('error', 'critical'))}\n"
        f"nb_avertissements: {sum(1 for e in entrees if e['niveau'] == 'warning')}\n"
        f"niveau_dominant: {niveau_dominant(entrees)}\n"
        "EXEMPLES:\n"
        f"{json.dumps(exemples, ensure_ascii=False, indent=2)}"
    )

    command = [ollama_path, "run", model, "--prompt", prompt] if ollama_path else ["ollama", "run", model, "--prompt", prompt]
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=timeout,
    )

    if completed.returncode != 0:
        raise RuntimeError(
            f"Ollama failed (code {completed.returncode}): {completed.stderr.strip()}"
        )

    response = _parse_json_output(completed.stdout)
    response.setdefault("resultat", "Analyse Ollama sans résumé disponible.")
    return response


def _identifier_cause_et_recommandation(messages):
    texte_global = " ".join(messages).lower()
    for regle in CAUSES_RECOMMANDATIONS:
        for mot in regle["mots_cles"]:
            if mot in texte_global:
                return regle["cause"], regle["recommandation"]
    return DEFAULT_CAUSE, DEFAULT_RECOMMANDATION


def _extraire_features(entrees):
    """Transforme chaque entrée de log en vecteur de features numériques."""
    niveau_score = {"debug": 0, "info": 1, "warning": 2, "error": 3, "critical": 4}
    features = []
    for e in entrees:
        message = e["message"]
        longueur = len(message)
        nb_mots_critiques = sum(
            1 for regle in CAUSES_RECOMMANDATIONS for mot in regle["mots_cles"] if mot in message.lower()
        )
        nb_chiffres = len(re.findall(r"\d", message))
        niveau = niveau_score.get(e["niveau"], 1)
        features.append([longueur, nb_mots_critiques, nb_chiffres, niveau])
    return np.array(features, dtype=float)


def analyser_log(
    contenu,
    format_fichier,
    source_defaut="inconnue",
    contamination=0.1,
    use_ollama=False,
    ollama_model="llama2",
    ollama_timeout=30,
    ollama_path=None,
):
    """
    Analyse complète d'un fichier de log importé.

    Retourne un dict prêt à être stocké dans le modèle Analyse :
    {
        "anomalie_detectee": bool,
        "score_anomalie": float,       # entre 0 (normal) et 1 (très anormal)
        "gravite": "faible" | "moyenne" | "élevée",
        "cause_probable": str,
        "recommandation": str,
        "resultat": str,                # résumé texte structuré
        "niveau_dominant": str,
        "nb_entrees": int,
        "nb_erreurs": int,
        "nb_avertissements": int,
    }
    """
    entrees = pretraiter(contenu, format_fichier, source_defaut)

    if use_ollama and _is_ollama_available(ollama_path):
        try:
            return _analyser_avec_ollama(entrees, ollama_model, ollama_timeout, ollama_path)
        except Exception as exc:
            print(f"Ollama analysis failed, fallback to built-in detector: {exc}")

    if not entrees:
        return {
            "anomalie_detectee": False,
            "score_anomalie": 0.0,
            "gravite": "faible",
            "cause_probable": "Fichier vide ou illisible",
            "recommandation": "Vérifier le format et le contenu du fichier importé",
            "resultat": "Aucune entrée exploitable n'a été trouvée dans ce fichier.",
            "niveau_dominant": "info",
            "nb_entrees": 0,
            "nb_erreurs": 0,
            "nb_avertissements": 0,
        }

    nb_erreurs = sum(1 for e in entrees if e["niveau"] in ("error", "critical"))
    nb_avertissements = sum(1 for e in entrees if e["niveau"] == "warning")
    niveau_global = niveau_dominant(entrees)

    features = _extraire_features(entrees)

    anomalie_detectee = False
    score_anomalie = 0.0

    # IsolationForest nécessite plusieurs échantillons ; sinon on retombe sur des règles simples
    if len(entrees) >= 5:
        modele = IsolationForest(
            n_estimators=100,
            contamination=min(max(contamination, 0.01), 0.5),
            random_state=42,
        )
        predictions = modele.fit_predict(features)  # -1 = anomalie, 1 = normal
        scores_bruts = modele.decision_function(features)  # plus c'est bas, plus c'est anormal

        nb_anomalies = int(np.sum(predictions == -1))
        anomalie_detectee = nb_anomalies > 0
        # Normalisation du score en [0, 1] : 1 = très anormal
        score_min, score_max = scores_bruts.min(), scores_bruts.max()
        if score_max - score_min > 1e-9:
            score_norm = 1 - (scores_bruts - score_min) / (score_max - score_min)
        else:
            score_norm = np.zeros_like(scores_bruts)
        score_anomalie = float(np.max(score_norm)) if len(score_norm) else 0.0
    else:
        # Trop peu d'entrées pour du ML fiable : règle simple basée sur la présence d'erreurs
        anomalie_detectee = nb_erreurs > 0
        score_anomalie = min(1.0, nb_erreurs / max(len(entrees), 1) + 0.3 * anomalie_detectee)

    # Renforcement : toute présence d'un niveau critique est toujours considérée comme une anomalie
    if niveau_global in ("critical", "error"):
        anomalie_detectee = True
        score_anomalie = max(score_anomalie, 0.7 if niveau_global == "error" else 0.9)

    if score_anomalie >= 0.66 or niveau_global == "critical":
        gravite = "élevée"
    elif score_anomalie >= 0.33 or niveau_global in ("error", "warning"):
        gravite = "moyenne"
    else:
        gravite = "faible"

    messages_suspects = [e["message"] for e in entrees if e["niveau"] in ("error", "critical", "warning")]
    cause, recommandation = _identifier_cause_et_recommandation(messages_suspects or [e["message"] for e in entrees])

    resultat = (
        f"anomalie_detectee: {str(anomalie_detectee).lower()}\n"
        f"gravite: {gravite}\n"
        f"cause_probable: {cause}\n"
        f"recommandation: {recommandation}\n"
        f"entrees_analysees: {len(entrees)}\n"
        f"erreurs: {nb_erreurs}\n"
        f"avertissements: {nb_avertissements}"
    )

    return {
        "anomalie_detectee": anomalie_detectee,
        "score_anomalie": round(score_anomalie, 4),
        "gravite": gravite,
        "cause_probable": cause,
        "recommandation": recommandation,
        "resultat": resultat,
        "niveau_dominant": niveau_global,
        "nb_entrees": len(entrees),
        "nb_erreurs": nb_erreurs,
        "nb_avertissements": nb_avertissements,
    }
