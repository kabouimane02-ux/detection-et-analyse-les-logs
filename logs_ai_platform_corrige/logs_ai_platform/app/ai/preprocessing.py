"""
Prétraitement des logs : nettoyage, normalisation et structuration
(section 4.3 du cahier des charges).

Chaque entrée normalisée est un dict :
{
    "timestamp": datetime | None,
    "niveau": "info" | "warning" | "error" | "critical",
    "source": str,
    "message": str,
}
"""
import csv
import io
import json
import re
from datetime import datetime

NIVEAUX_CONNUS = ["critical", "error", "warning", "info", "debug"]

# Motifs d'horodatage courants (ISO, syslog, Apache-like)
TIMESTAMP_PATTERNS = [
    r"(?P<ts>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})",
    r"(?P<ts>\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2})",
    r"(?P<ts>[A-Z][a-z]{2}\s+\d{1,2} \d{2}:\d{2}:\d{2})",
]

NIVEAU_KEYWORDS = {
    "critical": ["critical", "fatal", "panic"],
    "error": ["error", "exception", "fail", "échec", "erreur", "traceback"],
    "warning": ["warning", "warn", "avertissement", "deprecated", "timeout"],
    "info": ["info", "information", "notice"],
    "debug": ["debug"],
}


def _detecter_niveau(texte):
    texte_bas = texte.lower()
    for niveau, mots in NIVEAU_KEYWORDS.items():
        for mot in mots:
            if mot in texte_bas:
                return niveau
    return "info"


def _extraire_timestamp(ligne):
    for pattern in TIMESTAMP_PATTERNS:
        match = re.search(pattern, ligne)
        if match:
            return match.group("ts")
    return None


def parser_texte_brut(contenu, source_defaut="inconnue"):
    """Parse un fichier .txt / .log ligne par ligne."""
    entrees = []
    for ligne in contenu.splitlines():
        ligne = ligne.strip()
        if not ligne:
            continue
        entrees.append({
            "timestamp": _extraire_timestamp(ligne),
            "niveau": _detecter_niveau(ligne),
            "source": source_defaut,
            "message": ligne,
        })
    return entrees


def parser_csv(contenu, source_defaut="inconnue"):
    """Parse un fichier CSV. Colonnes attendues (flexibles) : timestamp, level/niveau, source, message."""
    entrees = []
    reader = csv.DictReader(io.StringIO(contenu))
    for row in reader:
        row_lower = {k.lower().strip(): v for k, v in row.items() if k}
        message = row_lower.get("message") or row_lower.get("msg") or str(row)
        niveau = (row_lower.get("level") or row_lower.get("niveau") or _detecter_niveau(message)).lower()
        if niveau not in NIVEAUX_CONNUS:
            niveau = _detecter_niveau(message)
        entrees.append({
            "timestamp": row_lower.get("timestamp") or row_lower.get("date"),
            "niveau": niveau,
            "source": row_lower.get("source", source_defaut),
            "message": message,
        })
    return entrees


def parser_json(contenu, source_defaut="inconnue"):
    """Parse un fichier JSON : soit une liste d'objets, soit un objet par ligne (JSON Lines)."""
    entrees = []
    contenu = contenu.strip()
    try:
        data = json.loads(contenu)
        if isinstance(data, dict):
            data = [data]
    except json.JSONDecodeError:
        data = []
        for ligne in contenu.splitlines():
            ligne = ligne.strip()
            if not ligne:
                continue
            try:
                data.append(json.loads(ligne))
            except json.JSONDecodeError:
                continue

    for obj in data:
        if not isinstance(obj, dict):
            continue
        obj_lower = {k.lower(): v for k, v in obj.items()}
        message = str(obj_lower.get("message") or obj_lower.get("msg") or obj)
        niveau = str(obj_lower.get("level") or obj_lower.get("niveau") or _detecter_niveau(message)).lower()
        if niveau not in NIVEAUX_CONNUS:
            niveau = _detecter_niveau(message)
        entrees.append({
            "timestamp": obj_lower.get("timestamp") or obj_lower.get("date"),
            "niveau": niveau,
            "source": obj_lower.get("source", source_defaut),
            "message": message,
        })
    return entrees


def pretraiter(contenu, format_fichier, source_defaut="inconnue"):
    """Point d'entrée unique du prétraitement, dispatch selon le format."""
    format_fichier = (format_fichier or "").lower()
    if format_fichier == "csv":
        return parser_csv(contenu, source_defaut)
    if format_fichier == "json":
        return parser_json(contenu, source_defaut)
    return parser_texte_brut(contenu, source_defaut)


def niveau_dominant(entrees):
    """Détermine le niveau de sévérité global d'un fichier de logs (le plus grave observé)."""
    priorite = {"critical": 4, "error": 3, "warning": 2, "info": 1, "debug": 0}
    if not entrees:
        return "info"
    return max(entrees, key=lambda e: priorite.get(e["niveau"], 0))["niveau"]
