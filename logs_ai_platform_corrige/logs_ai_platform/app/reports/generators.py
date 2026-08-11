"""
Génération de rapports (section "Rapports" du cahier des charges) :
export PDF, CSV et Excel des logs/alertes/analyses.
"""
import csv
import io
from datetime import datetime

from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

from app.models import Log, Analyse, Alerte


def _entetes_communes():
    return ["ID", "Fichier", "Source", "Date import", "Niveau", "Gravité", "Anomalie", "Cause probable"]


def _lignes_logs(logs):
    lignes = []
    for log in logs:
        derniere_analyse = log.analyses.order_by(Analyse.date_analyse.desc()).first()
        lignes.append([
            log.id,
            log.nom_fichier,
            log.source or "-",
            log.date_import.strftime("%Y-%m-%d %H:%M"),
            log.niveau,
            derniere_analyse.gravite if derniere_analyse else "-",
            "Oui" if (derniere_analyse and derniere_analyse.anomalie_detectee) else "Non",
            derniere_analyse.cause_probable if derniere_analyse else "-",
        ])
    return lignes


def generer_csv(logs):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(_entetes_communes())
    writer.writerows(_lignes_logs(logs))
    buffer.seek(0)
    return io.BytesIO(buffer.getvalue().encode("utf-8-sig"))


def generer_excel(logs):
    wb = Workbook()
    ws = wb.active
    ws.title = "Rapport logs"
    ws.append(_entetes_communes())
    for cell in ws[1]:
        cell.font = cell.font.copy(bold=True)
    for ligne in _lignes_logs(logs):
        ws.append(ligne)
    for colonne in ws.columns:
        largeur = max((len(str(c.value)) for c in colonne if c.value is not None), default=10)
        ws.column_dimensions[colonne[0].column_letter].width = min(largeur + 2, 60)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def generer_pdf(logs, stats=None):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    styles = getSampleStyleSheet()
    titre_style = ParagraphStyle("Titre", parent=styles["Heading1"], textColor=colors.HexColor("#1a3a6b"))

    elements = []
    elements.append(Paragraph("Rapport d'analyse des logs — Détection IA", titre_style))
    elements.append(Paragraph(f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}", styles["Normal"]))
    elements.append(Spacer(1, 0.5 * cm))

    if stats:
        elements.append(Paragraph(
            f"Total logs : {stats.get('total_logs', 0)} | "
            f"Erreurs : {stats.get('total_erreurs', 0)} | "
            f"Avertissements : {stats.get('total_avertissements', 0)} | "
            f"Anomalies détectées : {stats.get('total_anomalies', 0)}",
            styles["Normal"],
        ))
        elements.append(Spacer(1, 0.5 * cm))

    data = [_entetes_communes()] + _lignes_logs(logs)
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a3a6b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f4f8")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return buffer
