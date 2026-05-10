"""
AirEka — Rapport d'Analyse Professionnelle · Décideurs
Format institutionnel · Times-Roman · Fond blanc · Analyses IA intégrées
Deepstats Consulting · IndabaX Cameroon 2026

Déploiement-safe : aucune dépendance système externe, aucun fichier de police,
aucun accès disque — tout est généré en mémoire (io.BytesIO).
"""

import io
import os
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether, PageBreak, Image,
)
from reportlab.pdfgen import canvas as rl_canvas

# ─────────────────────────────────────────────────────────────────────────────
# Dimensions & palette
# ─────────────────────────────────────────────────────────────────────────────
PAGE_W, PAGE_H = A4            # 595.27 × 841.89 pt

_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "assets")
LOGO_AIREKA    = os.path.join(_ASSETS, "AirEka.jpeg")
LOGO_DEEPSTATS = os.path.join(_ASSETS, "Logo_DeepStats.png")

C_NAVY   = HexColor("#1a2744")
C_GOLD   = HexColor("#b8960a")
C_BLUE   = HexColor("#2e5fa3")
C_BODY   = HexColor("#1a1a1a")
C_MUTED  = HexColor("#555555")
C_ROW1   = HexColor("#f2f5f9")
C_HDR    = HexColor("#d8e6f3")
C_BORDER = HexColor("#9eb3c7")

MARGIN = 2.5 * cm
HDR_H  = 1.7 * cm
FTR_H  = 1.4 * cm

# ─────────────────────────────────────────────────────────────────────────────
# Utilitaires AQI
# ─────────────────────────────────────────────────────────────────────────────
def _aqi_hex(v: float) -> str:
    if v <= 50:   return "#2a7a2a"
    if v <= 100:  return "#b8860b"
    if v <= 150:  return "#c85800"
    if v <= 200:  return "#a00000"
    return "#6b21a8"

def _aqi_label(v: float) -> str:
    if v <= 50:   return "Bon"
    if v <= 100:  return "Modéré"
    if v <= 150:  return "Mauvais (groupes sensibles)"
    if v <= 200:  return "Mauvais"
    return "Très mauvais"

def _priority(v: float) -> tuple:
    if v > 150: return ("URGENT",  "#a00000")
    if v > 100: return ("ÉLEVÉ",   "#c85800")
    if v > 50:  return ("MODÉRÉ",  "#b8860b")
    return             ("NORMAL",  "#2a7a2a")

def _aqi_light_bg(v: float) -> HexColor:
    """Fond pastel clair selon l'AQI, lisible sur blanc."""
    if v <= 50:   return HexColor("#e8f5e9")
    if v <= 100:  return HexColor("#fff8e1")
    if v <= 150:  return HexColor("#fff3e0")
    if v <= 200:  return HexColor("#ffebee")
    return HexColor("#f3e5f5")

_COL_LIGHT_BG = {
    "#2e5fa3": HexColor("#e3f2fd"),
    "#c85800": HexColor("#fff3e0"),
    "#b8860b": HexColor("#fff8e1"),
    "#a00000": HexColor("#ffebee"),
    "#2a7a2a": HexColor("#e8f5e9"),
    "#6b21a8": HexColor("#f3e5f5"),
}


# ─────────────────────────────────────────────────────────────────────────────
# En-tête / pied de page (dessinés sur chaque page de contenu)
# ─────────────────────────────────────────────────────────────────────────────
def _draw_header_footer(c: rl_canvas.Canvas, doc):
    c.saveState()
    now_str = datetime.now().strftime("%d/%m/%Y")

    # Bande navy en haut
    c.setFillColor(C_NAVY)
    c.rect(0, PAGE_H - HDR_H, PAGE_W, HDR_H, fill=1, stroke=0)
    # Liseré or sous le bandeau
    c.setStrokeColor(C_GOLD)
    c.setLineWidth(1.5)
    c.line(0, PAGE_H - HDR_H, PAGE_W, PAGE_H - HDR_H)

    c.setFillColor(white)
    c.setFont("Times-Bold", 11)
    c.drawString(MARGIN, PAGE_H - HDR_H + 0.55 * cm, "AirEka Cameroun")

    c.setFont("Times-Roman", 9)
    c.setFillColor(HexColor("#a8c0d8"))
    c.drawCentredString(
        PAGE_W / 2, PAGE_H - HDR_H + 0.55 * cm,
        "Rapport d'Analyse Stratégique : Qualité de l'Air"
    )
    c.setFont("Times-Roman", 8)
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - HDR_H + 0.55 * cm, now_str)

    # Liseré or au-dessus du pied de page
    c.setStrokeColor(C_GOLD)
    c.setLineWidth(0.5)
    c.line(MARGIN, FTR_H, PAGE_W - MARGIN, FTR_H)

    c.setFillColor(C_MUTED)
    c.setFont("Times-Italic", 7.5)
    c.drawString(
        MARGIN, FTR_H / 2 - 2,
        "Deepstats Consulting · IndabaX Cameroon 2026 · deepstats.contact@gmail.com · CONFIDENTIEL"
    )
    c.setFont("Times-Bold", 8.5)
    c.setFillColor(C_NAVY)
    c.drawRightString(PAGE_W - MARGIN, FTR_H / 2 - 2, f"— {doc.page} —")

    c.restoreState()


# ─────────────────────────────────────────────────────────────────────────────
# Page de couverture
# ─────────────────────────────────────────────────────────────────────────────
def _draw_cover(c: rl_canvas.Canvas, nat_aqi: float, cities_count: int,
                alert_count: int, critical_count: int,
                nat_pm25: float, gen_date: str):
    # Fond blanc
    c.setFillColor(white)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    # Bande navy supérieure
    c.setFillColor(C_NAVY)
    c.rect(0, PAGE_H - 4.5 * cm, PAGE_W, 4.5 * cm, fill=1, stroke=0)
    c.setStrokeColor(C_GOLD)
    c.setLineWidth(2.5)
    c.line(0, PAGE_H - 4.5 * cm, PAGE_W, PAGE_H - 4.5 * cm)

    c.setFillColor(white)
    c.setFont("Times-Bold", 17)
    c.drawString(MARGIN, PAGE_H - 2.0 * cm, "AirEka Cameroun")
    c.setFont("Times-Roman", 9)
    c.setFillColor(HexColor("#a8c0d8"))
    c.drawString(MARGIN, PAGE_H - 2.7 * cm,
                 "Surveillance de la qualité de l'air · 40 villes · 10 régions")

    c.setFont("Times-Italic", 9)
    c.setFillColor(HexColor("#c8daea"))
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 2.0 * cm, "Deepstats Consulting")
    c.setFont("Times-Roman", 8)
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 2.7 * cm, "IndabaX Cameroon 2026")

    # Filet or avant le titre
    c.setStrokeColor(C_GOLD)
    c.setLineWidth(0.8)
    c.line(MARGIN, PAGE_H - 6.2 * cm, PAGE_W - MARGIN, PAGE_H - 6.2 * cm)

    # Titre principal
    c.setFillColor(C_NAVY)
    c.setFont("Times-Bold", 28)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 7.5 * cm, "RAPPORT D'ANALYSE")
    c.setFont("Times-Bold", 21)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 8.6 * cm,
                        "STRATÉGIQUE DE LA QUALITÉ DE L'AIR")
    c.setFont("Times-Italic", 13)
    c.setFillColor(C_BLUE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 9.6 * cm,
                        "République du Cameroun : Évaluation nationale")

    c.setStrokeColor(C_GOLD)
    c.setLineWidth(0.8)
    c.line(MARGIN, PAGE_H - 10.3 * cm, PAGE_W - MARGIN, PAGE_H - 10.3 * cm)

    # Cercle AQI central
    cx = PAGE_W / 2
    cy = PAGE_H / 2 - 0.5 * cm
    r  = 3.2 * cm
    aqi_col = HexColor(_aqi_hex(nat_aqi))
    c.setStrokeColor(C_NAVY)
    c.setLineWidth(1)
    c.circle(cx, cy, r + 5, fill=0, stroke=1)
    c.setStrokeColor(aqi_col)
    c.setLineWidth(4)
    c.circle(cx, cy, r, fill=0, stroke=1)
    c.setFillColor(white)
    c.circle(cx, cy, r - 4, fill=1, stroke=0)
    c.setFillColor(aqi_col)
    c.setFont("Times-Bold", 44)
    c.drawCentredString(cx, cy + 0.4 * cm, f"{nat_aqi:.0f}")
    c.setFont("Times-Roman", 10)
    c.setFillColor(C_MUTED)
    c.drawCentredString(cx, cy - 0.9 * cm, "INDICE AQI NATIONAL")
    c.setFont("Times-Bold", 10)
    c.setFillColor(aqi_col)
    c.drawCentredString(cx, cy - 1.7 * cm, _aqi_label(nat_aqi).upper())

    # Boîtes KPI
    kpis = [
        (f"{cities_count}", "Villes surveillées", "#2e5fa3"),
        (f"{nat_pm25:.1f}", "PM2.5 moy. (µg/m³)", "#c85800"),
        (f"{alert_count}",  "En alerte (AQI>100)", "#b8860b"),
        (f"{critical_count}", "Critiques (AQI>150)", "#a00000"),
    ]
    kw = (PAGE_W - 2 * MARGIN) / len(kpis)
    ky = 5.5 * cm
    for i, (val, label, col) in enumerate(kpis):
        kx = MARGIN + i * kw
        c.setStrokeColor(HexColor(col))
        c.setFillColor(_COL_LIGHT_BG.get(col, HexColor("#f5f5f5")))
        c.setLineWidth(1.5)
        c.roundRect(kx + 0.2 * cm, ky - 0.8 * cm, kw - 0.4 * cm, 2.2 * cm, 5,
                    fill=1, stroke=1)
        c.setFillColor(HexColor(col))
        c.setFont("Times-Bold", 26)
        c.drawCentredString(kx + kw / 2, ky + 0.5 * cm, val)
        c.setFillColor(C_MUTED)
        c.setFont("Times-Roman", 7.5)
        c.drawCentredString(kx + kw / 2, ky - 0.4 * cm, label)

    # Bande navy inférieure
    c.setFillColor(C_NAVY)
    c.rect(0, 0, PAGE_W, 2.2 * cm, fill=1, stroke=0)
    c.setStrokeColor(C_GOLD)
    c.setLineWidth(2)
    c.line(0, 2.2 * cm, PAGE_W, 2.2 * cm)
    c.setFillColor(HexColor("#a8c0d8"))
    c.setFont("Times-Italic", 8)
    c.drawCentredString(PAGE_W / 2, 0.85 * cm, f"Document généré le {gen_date}")


# ─────────────────────────────────────────────────────────────────────────────
# Styles de texte (Times-Roman partout)
# ─────────────────────────────────────────────────────────────────────────────
def _styles() -> dict:
    S = {}

    S["h1"] = ParagraphStyle(
        "h1", fontName="Times-Bold", fontSize=15,
        textColor=C_NAVY, spaceBefore=18, spaceAfter=2,
        alignment=TA_LEFT, leading=20)

    S["h2"] = ParagraphStyle(
        "h2", fontName="Times-Bold", fontSize=12,
        textColor=C_NAVY, spaceBefore=14, spaceAfter=3,
        alignment=TA_LEFT, leading=16)

    S["body"] = ParagraphStyle(
        "body", fontName="Times-Roman", fontSize=10.5,
        textColor=C_BODY, spaceBefore=0, spaceAfter=7,
        leading=15.5, alignment=TA_JUSTIFY)

    S["bold"] = ParagraphStyle(
        "bold", fontName="Times-Bold", fontSize=10.5,
        textColor=C_BODY, spaceBefore=0, spaceAfter=4, leading=14)

    S["caption"] = ParagraphStyle(
        "caption", fontName="Times-Italic", fontSize=8.5,
        textColor=C_MUTED, spaceBefore=2, spaceAfter=10,
        alignment=TA_CENTER, leading=12)

    S["sec_num"] = ParagraphStyle(
        "sec_num", fontName="Times-BoldItalic", fontSize=8.5,
        textColor=C_GOLD, spaceBefore=0, spaceAfter=0, alignment=TA_LEFT)

    S["th"] = ParagraphStyle(
        "th", fontName="Times-Bold", fontSize=9.5,
        textColor=C_NAVY, alignment=TA_CENTER, leading=12)

    S["td_c"] = ParagraphStyle(
        "td_c", fontName="Times-Roman", fontSize=9.5,
        textColor=C_BODY, alignment=TA_CENTER, leading=12)

    S["td_l"] = ParagraphStyle(
        "td_l", fontName="Times-Roman", fontSize=9.5,
        textColor=C_BODY, alignment=TA_LEFT, leading=12)

    S["td_bold"] = ParagraphStyle(
        "td_bold", fontName="Times-Bold", fontSize=9.5,
        textColor=C_BODY, alignment=TA_LEFT, leading=12)

    S["reco_title"] = ParagraphStyle(
        "reco_title", fontName="Times-Bold", fontSize=10,
        textColor=C_NAVY, alignment=TA_LEFT, leading=13)

    S["reco_body"] = ParagraphStyle(
        "reco_body", fontName="Times-Roman", fontSize=9.5,
        textColor=C_BODY, alignment=TA_JUSTIFY, leading=13)

    return S


def _section_header(num: str, title: str, S: dict) -> list:
    return [
        Paragraph(f"Section {num}", S["sec_num"]),
        Paragraph(title, S["h1"]),
        HRFlowable(width="100%", thickness=1.5, color=C_GOLD,
                   spaceBefore=2, spaceAfter=10),
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Appels IA (avec fallbacks)
# ─────────────────────────────────────────────────────────────────────────────
def _llm(prompt: str, max_tokens: int = 350) -> str:
    try:
        from services.ai_commentary import call_llm
        return call_llm(prompt, max_tokens=max_tokens, temperature=0.3, lang="fr") or ""
    except Exception:
        return ""


def _ai_executive_summary(nat_aqi, nat_pm25, nat_no2, n_cities,
                           n_alert, n_critical, worst_region,
                           best_region, worst_city, best_city) -> str:
    month = datetime.now().strftime("%B %Y")
    result = _llm(f"""Rédige le résumé exécutif d'un rapport officiel sur la qualité de l'air au Cameroun,
à destination des décideurs gouvernementaux.

Données nationales — {month} :
- AQI national : {nat_aqi:.0f} ({_aqi_label(nat_aqi)})
- PM2.5 moyen : {nat_pm25:.1f} µg/m³ ({nat_pm25/15:.1f}× seuil OMS)
- NO₂ moyen : {nat_no2:.1f} µg/m³
- {n_cities} villes surveillées, {n_alert} en alerte (AQI>100), {n_critical} critiques (AQI>150)
- Région la plus exposée : {worst_region} | Région la moins exposée : {best_region}
- Ville la plus polluée : {worst_city} | Ville la moins polluée : {best_city}

Rédige 3 paragraphes (style rapport ministériel) :
1. Synthèse de la situation nationale et niveau global de pollution
2. Principaux enjeux identifiés — zones critiques et polluants préoccupants
3. Orientation stratégique générale (sans énumérer les mesures détaillées)

Ton formel et factuel. Pas de puces ni de titres. Environ 200 mots.""", 450)
    if result:
        return result
    return (
        f"La plateforme AirEka enregistre, pour la période de {month}, un indice de qualité "
        f"de l'air national de {nat_aqi:.0f}, correspondant au niveau « {_aqi_label(nat_aqi)} » "
        f"selon les critères de l'Agence de Protection de l'Environnement. Sur les {n_cities} "
        f"villes couvertes par le réseau de surveillance, {n_alert} dépassent le seuil d'alerte "
        f"fixé à 100 AQI, dont {n_critical} en situation critique nécessitant une intervention immédiate. "
        f"La concentration moyenne de particules fines PM2.5 s'établit à {nat_pm25:.1f} µg/m³, "
        f"soit {nat_pm25/15:.1f} fois la valeur guide annuelle de l'Organisation Mondiale de la Santé.\n\n"
        f"La disparité géographique est marquée : la région {worst_region} concentre les niveaux "
        f"de pollution les plus élevés, en lien avec l'intensité de l'activité industrielle et "
        f"du trafic motorisé, tandis que la région {best_region} bénéficie de conditions "
        f"atmosphériques plus favorables. Cette hétérogénéité territoriale doit orienter la "
        f"priorisation des interventions publiques.\n\n"
        f"Au regard de ces constats, une stratégie différenciée s'impose, combinant des mesures "
        f"d'urgence dans les zones critiques et un cadre réglementaire renforcé pour l'ensemble "
        f"du territoire national. Les recommandations détaillées sont présentées dans la section dédiée."
    )


def _ai_national_comment(sorted_regions: list) -> str:
    top3 = "\n".join(
        f"- {r}: AQI={s['aqi_avg']:.0f}, PM2.5={s['pm25_avg']:.1f} µg/m³, NO₂={s['no2_avg']:.1f} µg/m³"
        for r, s in sorted_regions[:3]
    )
    result = _llm(f"""Analyse la distribution géographique de la pollution atmosphérique au Cameroun.

Trois régions les plus polluées :
{top3}

En 2 paragraphes professionnels :
1. Facteurs explicatifs des disparités régionales (industrie, urbanisation, saisonnalité, topographie)
2. Implications pour la gouvernance territoriale et priorisation des interventions

Style rapport d'expert institutionnel. Pas de puces ni de titres.""", 320)
    if result:
        return result
    r, s = sorted_regions[0]
    return (
        f"L'analyse territoriale révèle des disparités significatives entre les dix régions du Cameroun. "
        f"La région {r}, avec un AQI moyen de {s['aqi_avg']:.0f}, concentre les principales sources "
        f"d'émission atmosphérique, en lien probable avec la densité du tissu industriel et l'intensité "
        f"du trafic urbain. Les régions septentrionales présentent par ailleurs des pics saisonniers "
        f"importants en saison sèche, en raison des feux de végétation et du transport de poussières sahariennes.\n\n"
        f"Ces inégalités territoriales impliquent une approche différenciée dans la conception et "
        f"la mise en œuvre des politiques publiques de qualité de l'air. Un mécanisme de transfert "
        f"de ressources vers les collectivités les plus exposées, assorti d'objectifs chiffrés de "
        f"réduction des émissions, constituerait un levier d'action efficace et équitable."
    )


def _ai_pollutant_comment(pm25, no2, o3) -> str:
    result = _llm(f"""Commente les concentrations de polluants atmosphériques pour un rapport décideur.

Moyennes nationales : PM2.5={pm25:.1f} µg/m³ ({pm25/15:.1f}× OMS), NO₂={no2:.1f} µg/m³ ({no2/10:.1f}× OMS), O₃={o3:.1f} µg/m³.

En 2 paragraphes (style rapport institutionnel) :
1. Interprétation sanitaire des niveaux observés et populations les plus exposées
2. Polluants prioritaires justifiant une action réglementaire immédiate

Ton formel. Pas de puces.""", 300)
    if result:
        return result
    return (
        f"Les particules fines PM2.5, avec une concentration nationale moyenne de {pm25:.1f} µg/m³, "
        f"constituent le principal facteur de risque sanitaire. Ce niveau, {pm25/15:.1f} fois "
        f"supérieur à la valeur guide de l'OMS, expose chroniquement la population à des risques "
        f"respiratoires et cardiovasculaires, avec un impact disproportionné sur les enfants, "
        f"les personnes âgées et les individus souffrant de pathologies chroniques.\n\n"
        f"Le dioxyde d'azote, émis principalement par le trafic motorisé et les installations de "
        f"combustion, affiche une concentration de {no2:.1f} µg/m³, dépassant la norme OMS. "
        f"Ces deux polluants (PM2.5 et NO₂) doivent faire l'objet de normes d'émission "
        f"contraignantes, assortis d'un dispositif de contrôle et de sanction opérationnel."
    )


def _ai_cities_comment(top5: list, best3: list) -> str:
    worst_txt = ", ".join(f"{c['city']} (AQI={c['aqi']:.0f})" for c in top5)
    best_txt  = ", ".join(f"{c['city']} (AQI={c['aqi']:.0f})" for c in best3)
    result = _llm(f"""Analyse la situation des villes camerounaises pour un rapport décideur.

Villes les plus polluées : {worst_txt}
Villes les moins polluées : {best_txt}

En 2 paragraphes :
1. Caractérisation des villes critiques — facteurs de risque et populations exposées
2. Enseignements à tirer des villes les moins polluées pour guider la politique nationale

Style rapport institutionnel. Formel. Pas de puces.""", 300)
    if result:
        return result
    worst = top5[0] if top5 else {}
    best  = best3[-1] if best3 else {}
    return (
        f"Parmi les quarante villes sous surveillance, {worst.get('city','N/A')} enregistre "
        f"l'indice de qualité de l'air le plus préoccupant. Ces agglomérations partagent "
        f"généralement des caractéristiques communes : forte densité du trafic motorisé, "
        f"présence d'unités industrielles peu régulées, et croissance urbaine rapide limitant "
        f"les espaces verts. L'exposition de populations vulnérables, notamment les enfants "
        f"scolarisés à proximité d'axes routiers, constitue un enjeu sanitaire immédiat.\n\n"
        f"À l'inverse, {best.get('city','N/A')} et les villes les moins polluées illustrent "
        f"l'effet positif d'une couverture forestière importante et d'une activité économique "
        f"moins intensive. Ces territoires offrent un cadre de référence pour la définition "
        f"d'objectifs de qualité de l'air nationaux réalistes et pour la valorisation "
        f"des pratiques vertueuses à capitaliser à l'échelle nationale."
    )


def _ai_recommendations(nat_aqi, nat_pm25, worst_region, n_alert, n_critical) -> list:
    raw = _llm(f"""Génère 5 recommandations stratégiques pour le gouvernement camerounais — qualité de l'air.

Contexte : AQI national={nat_aqi:.0f} ({_aqi_label(nat_aqi)}), PM2.5={nat_pm25:.1f} µg/m³ ({nat_pm25/15:.1f}× OMS),
{n_alert} villes en alerte, {n_critical} critiques. Région prioritaire : {worst_region}.

Format strict — une recommandation par ligne :
TITRE (max 7 mots) | DESCRIPTION (actions concrètes, délai réaliste, impact estimé) — 2-3 phrases.

Classer par urgence décroissante. Ton gouvernemental et technique.""", 550)

    recommendations = []
    if raw:
        for line in raw.strip().split("\n"):
            line = line.strip().lstrip("0123456789.-) ")
            if "|" in line:
                parts = line.split("|", 1)
                if len(parts) == 2 and parts[0].strip():
                    recommendations.append((parts[0].strip(), parts[1].strip()))

    if not recommendations:
        recommendations = [
            ("Plan d'urgence qualité de l'air",
             f"Activation immédiate d'un plan d'urgence dans les {n_critical} zones en situation critique "
             f"(AQI > 150), comprenant la restriction de circulation des véhicules à forte émission, "
             f"la suspension temporaire des activités industrielles non essentielles et la diffusion "
             f"de consignes sanitaires grand public. Délai d'exécution : 48 heures. "
             f"Impact estimé : réduction de 12 à 18 % des PM2.5 en zone urbaine."),
            ("Zones à faibles émissions dans les centres urbains",
             f"Mise en place de Zones à Faibles Émissions (ZFE) dans les centres-villes de Douala et Yaoundé, "
             f"interdisant les véhicules de norme EURO inférieure à 3 et imposant un contrôle technique "
             f"annuel obligatoire. Délai de mise en œuvre : 6 mois. "
             f"Impact estimé : réduction de 18 % des concentrations en NO₂."),
            (f"Audit et réglementation industrielle : {worst_region}",
             f"Instauration d'un audit obligatoire des émissions pour toutes les unités industrielles "
             f"de la région {worst_region}, avec obligation de mise en conformité sous 12 mois. "
             f"Introduction de pénalités financières progressives proportionnelles aux dépassements constatés. "
             f"Impact estimé : réduction de 25 % des émissions de SO₂ et de particules industrielles."),
            ("Programme national de reboisement urbain",
             f"Lancement d'un programme de plantation de 100 000 arbres en milieu urbain, "
             f"en priorité dans les 10 villes dont l'AQI dépasse 100. "
             f"Création de corridors verts le long des principaux axes routiers. "
             f"Horizon d'exécution : 24 mois. Impact estimé : réduction de 5 à 8 points d'AQI."),
            ("Extension du réseau de surveillance et alerte précoce",
             f"Extension du réseau de capteurs AirEka à 20 villes supplémentaires et déploiement "
             f"d'un système d'alerte SMS ciblant les populations vulnérables (établissements scolaires, "
             f"centres de santé). Mise en place d'un tableau de bord décisionnel accessible aux "
             f"préfectures et mairies. Délai : 12 mois. Impact : amélioration de la réactivité institutionnelle."),
        ]
    return recommendations


# ─────────────────────────────────────────────────────────────────────────────
# Graphiques matplotlib (retournent des Image Platypus, sans accès disque)
# ─────────────────────────────────────────────────────────────────────────────
def _fig_to_img(fig, width=15.5 * cm, height=8.5 * cm) -> Image:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight",
                facecolor="white", edgecolor="none")
    buf.seek(0)
    plt.close(fig)
    return Image(buf, width=width, height=height)


def _chart_regions(sorted_regions: list):
    labels = [r for r, _ in sorted_regions]
    aqis   = [s["aqi_avg"] for _, s in sorted_regions]
    colors = [_aqi_hex(v) for v in aqis]

    fig, ax = plt.subplots(figsize=(9.5, max(4.5, len(labels) * 0.5)))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    ax.barh(range(len(labels)), aqis, color=colors, height=0.62,
            edgecolor="#9eb3c7", linewidth=0.4)
    for threshold, lbl in [(50, "50"), (100, "100"), (150, "150")]:
        if threshold < max(aqis) * 1.1:
            ax.axvline(threshold, color="#9eb3c7", linestyle="--", linewidth=0.9, alpha=0.7)
            ax.text(threshold + 0.5, len(labels) - 0.5, lbl,
                    color="#555555", fontsize=7, va="top", fontfamily="serif")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=9, fontfamily="serif")
    ax.set_xlabel("Indice AQI moyen", fontsize=9, fontfamily="serif", color="#1a1a1a")
    ax.tick_params(axis="x", labelsize=8, colors="#1a1a1a")
    for i, val in enumerate(aqis):
        ax.text(val + 0.5, i, f"{val:.0f}", va="center", ha="left",
                fontsize=8, fontfamily="serif", color="#1a1a1a")
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color("#9eb3c7")
    ax.spines["bottom"].set_color("#9eb3c7")
    ax.set_xlim(0, max(aqis) * 1.18)
    ax.invert_yaxis()
    ax.set_title("Classement des régions par AQI moyen", fontsize=10,
                 fontfamily="serif", color="#1a2744", pad=8, fontweight="bold")
    plt.tight_layout(pad=0.5)
    return fig


def _chart_pollutants(sorted_regions: list, top_n: int = 7):
    items  = sorted_regions[:top_n]
    labels = [r for r, _ in items]
    pm25   = [s["pm25_avg"] for _, s in items]
    no2    = [s["no2_avg"]  for _, s in items]
    pm10   = [s.get("pm10_avg", s["pm25_avg"] * 1.8) for _, s in items]
    x = np.arange(len(labels))
    w = 0.26

    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    ax.bar(x - w,  pm25, w, label="PM2.5", color="#c85800", edgecolor="white", linewidth=0.4)
    ax.bar(x,      no2,  w, label="NO₂",   color="#2e5fa3", edgecolor="white", linewidth=0.4)
    ax.bar(x + w,  pm10, w, label="PM10",  color="#6b7280", edgecolor="white", linewidth=0.4)

    ax.axhline(15, color="#c85800", linestyle=":", linewidth=1, alpha=0.55,
               label="Seuil OMS PM2.5 (15)")
    ax.axhline(10, color="#2e5fa3", linestyle=":", linewidth=1, alpha=0.55,
               label="Seuil OMS NO₂ (10)")

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=28, ha="right", fontsize=8, fontfamily="serif")
    ax.set_ylabel("Concentration (µg/m³)", fontsize=9, fontfamily="serif", color="#1a1a1a")
    ax.tick_params(axis="y", labelsize=8, colors="#1a1a1a")
    ax.legend(fontsize=7.5, framealpha=0.9, edgecolor="#9eb3c7",
              prop={"family": "serif", "size": 7.5})
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color("#9eb3c7")
    ax.spines["bottom"].set_color("#9eb3c7")
    ax.set_title("Concentrations des polluants principaux par région",
                 fontsize=10, fontfamily="serif", color="#1a2744", pad=8, fontweight="bold")
    plt.tight_layout(pad=0.5)
    return fig


def _chart_top_cities(top_cities: list):
    labels = [c["city"] for c in top_cities]
    aqis   = [c["aqi"]  for c in top_cities]
    colors = [_aqi_hex(v) for v in aqis]

    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    ax.barh(range(len(labels)), aqis, color=colors, height=0.62,
            edgecolor="#9eb3c7", linewidth=0.4)
    for threshold in [50, 100, 150]:
        if threshold < max(aqis) * 1.1:
            ax.axvline(threshold, color="#9eb3c7", linestyle="--", linewidth=0.9, alpha=0.7)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=9, fontfamily="serif")
    ax.set_xlabel("Indice AQI", fontsize=9, fontfamily="serif", color="#1a1a1a")
    ax.tick_params(axis="x", labelsize=8, colors="#1a1a1a")
    for i, val in enumerate(aqis):
        ax.text(val + 0.5, i, f"{val:.0f}", va="center", ha="left",
                fontsize=8, fontfamily="serif", color="#1a1a1a")
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color("#9eb3c7")
    ax.spines["bottom"].set_color("#9eb3c7")
    ax.set_xlim(0, max(aqis) * 1.18)
    ax.invert_yaxis()
    ax.set_title("Top 10 villes : Indice AQI",
                 fontsize=10, fontfamily="serif", color="#1a2744", pad=8, fontweight="bold")
    plt.tight_layout(pad=0.5)
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# Tables Platypus
# ─────────────────────────────────────────────────────────────────────────────
_TS_BASE = [
    ("TOPPADDING",    (0, 0), (-1, -1), 7),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ("LEFTPADDING",   (0, 0), (-1, -1), 8),
    ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
    ("GRID",          (0, 0), (-1, -1), 0.35, C_BORDER),
    ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
]

def _region_table(sorted_regions: list, S: dict) -> Table:
    headers = ["#", "Région", "AQI moyen", "PM2.5\n(µg/m³)", "NO₂\n(µg/m³)", "Statut", "Priorité"]
    rows = [[Paragraph(h, S["th"]) for h in headers]]
    for i, (region, stats) in enumerate(sorted_regions, 1):
        aqi = stats["aqi_avg"]
        prio, pcol = _priority(aqi)
        rows.append([
            Paragraph(str(i), S["td_c"]),
            Paragraph(f"<b>{region}</b>", S["td_bold"]),
            Paragraph(
                f"<font color='{_aqi_hex(aqi)}'><b>{aqi:.0f}</b></font>",
                S["td_c"]),
            Paragraph(f"{stats['pm25_avg']:.1f}", S["td_c"]),
            Paragraph(f"{stats['no2_avg']:.1f}", S["td_c"]),
            Paragraph(
                f"<font color='{_aqi_hex(aqi)}'>{_aqi_label(aqi)}</font>",
                S["td_c"]),
            Paragraph(
                f"<font color='{pcol}'><b>{prio}</b></font>",
                S["td_c"]),
        ])
    col_w = [0.7*cm, 3.5*cm, 2.3*cm, 2.3*cm, 2.2*cm, 3.8*cm, 2.0*cm]
    t = Table(rows, colWidths=col_w, repeatRows=1)
    ts = TableStyle(_TS_BASE + [
        ("BACKGROUND",     (0, 0), (-1, 0),  C_HDR),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, C_ROW1]),
    ])
    for row_i, (_, stats) in enumerate(sorted_regions, 1):
        aqi = stats["aqi_avg"]
        ts.add("BACKGROUND", (2, row_i), (2, row_i), _aqi_light_bg(aqi))
    t.setStyle(ts)
    return t


def _top10_table(cities_data: list, S: dict) -> Table:
    top = sorted(cities_data, key=lambda x: x["aqi"], reverse=True)[:10]
    headers = ["#", "Ville", "Région", "AQI", "PM2.5\n(µg/m³)", "PM10\n(µg/m³)", "NO₂\n(µg/m³)", "Statut"]
    rows = [[Paragraph(h, S["th"]) for h in headers]]
    for i, c in enumerate(top, 1):
        aqi = c["aqi"]
        rows.append([
            Paragraph(str(i), S["td_c"]),
            Paragraph(f"<b>{c['city']}</b>", S["td_bold"]),
            Paragraph(c.get("region", "N/A"), S["td_c"]),
            Paragraph(f"<font color='{_aqi_hex(aqi)}'><b>{aqi}</b></font>", S["td_c"]),
            Paragraph(f"{c['pm25']:.1f}", S["td_c"]),
            Paragraph(f"{c.get('pm10', c['pm25']*1.8):.1f}", S["td_c"]),
            Paragraph(f"{c['no2']:.1f}", S["td_c"]),
            Paragraph(f"<font color='{_aqi_hex(aqi)}'>{_aqi_label(aqi)}</font>", S["td_c"]),
        ])
    col_w = [0.7*cm, 3.0*cm, 3.0*cm, 1.8*cm, 2.0*cm, 2.0*cm, 1.8*cm, 3.0*cm]
    t = Table(rows, colWidths=col_w, repeatRows=1)
    t.setStyle(TableStyle(_TS_BASE + [
        ("BACKGROUND",     (0, 0), (-1, 0),  C_HDR),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, C_ROW1]),
    ]))
    return t


def _reco_table(recommendations: list, S: dict) -> Table:
    priorities = ["URGENT", "ÉLEVÉ", "MODÉRÉ", "INFORMATION", "PRÉVENTION"]
    p_colors   = ["#a00000", "#c85800", "#b8860b", "#2e5fa3",  "#2a7a2a"]
    rows = []
    for i, (title, desc) in enumerate(recommendations[:5]):
        prio = priorities[i] if i < len(priorities) else "N/A"
        pcol = p_colors[i]   if i < len(p_colors)   else "#555555"
        rows.append([
            Paragraph(f"<b>{prio}</b>",
                      ParagraphStyle("_pp", fontName="Times-Bold", fontSize=8.5,
                                     textColor=HexColor(pcol), alignment=TA_CENTER)),
            Paragraph(f"<b>{title}</b>", S["reco_title"]),
            Paragraph(desc, S["reco_body"]),
        ])
    col_w = [2.0*cm, 4.8*cm, 9.5*cm]
    t = Table(rows, colWidths=col_w)
    p_bg = [
        HexColor("#ffebee"),  # URGENT
        HexColor("#fff3e0"),  # ÉLEVÉ
        HexColor("#fff8e1"),  # MODÉRÉ
        HexColor("#e3f2fd"),  # INFORMATION
        HexColor("#e8f5e9"),  # PRÉVENTION
    ]
    ts = TableStyle(_TS_BASE + [
        ("VALIGN",         (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [white, C_ROW1]),
    ])
    for i in range(min(len(rows), len(p_bg))):
        ts.add("BACKGROUND", (0, i), (0, i), p_bg[i])
    t.setStyle(ts)
    return t


def _methodology_table(S: dict) -> Table:
    items = [
        ("Collecte des données",
         "Données issues des prévisions du modèle LightGBM entraîné sur des données CAMS (Copernicus "
         "Atmosphere Monitoring Service) et enrichi par les archives Open-Meteo pour 40 villes camerounaises. "
         "Fréquence de mise à jour : quotidienne."),
        ("Calcul de l'indice AQI",
         "L'indice de qualité de l'air est calculé selon la formule US EPA-AQI appliquée aux polluants "
         "mesurés : PM2.5, PM10, NO₂ et O₃. Les seuils de référence sont ceux de l'OMS (2021)."),
        ("Modèles de prédiction",
         "Ensemble de modèles : LightGBM (principal), XGBoost (secondaire). "
         "Optimisation par Optuna, validation croisée 5-fold. "
         "Métriques de performance : R² = 0.967, MAE < 3.2 AQI."),
        ("Analyses d'interprétation",
         "Les commentaires analytiques sont générés par un modèle de langage (Llama 3.1 8B via HuggingFace) "
         "spécifiquement instruit pour l'analyse de données de qualité de l'air en contexte camerounais."),
        ("Contact & responsabilité",
         "Deepstats Consulting · deepstats.contact@gmail.com · IndabaX Cameroon 2026. "
         "Ce rapport est produit automatiquement à des fins d'aide à la décision. "
         "Les données doivent être croisées avec les sources officielles avant toute décision réglementaire."),
    ]
    rows = [[Paragraph(f"<b>{t}</b>", S["td_bold"]), Paragraph(d, S["reco_body"])]
            for t, d in items]
    col_w = [4.5*cm, 11.8*cm]
    t = Table(rows, colWidths=col_w)
    t.setStyle(TableStyle(_TS_BASE + [
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [white, C_ROW1]),
        ("VALIGN",         (0, 0), (-1, -1), "TOP"),
    ]))
    return t


# ─────────────────────────────────────────────────────────────────────────────
# Fonction principale
# ─────────────────────────────────────────────────────────────────────────────
def generate_decision_report(cities_data: list, region_stats: dict) -> bytes:
    """
    Génère le rapport décideur professionnel et retourne les bytes du PDF.
    Déploiement-safe : aucun accès disque, tout en mémoire.
    """
    gen_date = datetime.now().strftime("%d %B %Y à %H:%M")

    # ── Calculs globaux ───────────────────────────────────────────────
    def _avg(key, default=0):
        vals = [c.get(key, default) for c in cities_data if c.get(key) is not None]
        return round(sum(vals) / len(vals), 1) if vals else 0.0

    nat_aqi    = _avg("aqi")
    nat_pm25   = _avg("pm25")
    nat_no2    = _avg("no2")
    nat_o3     = _avg("o3")
    n_alert    = sum(1 for c in cities_data if c.get("aqi", 0) > 100)
    n_critical = sum(1 for c in cities_data if c.get("aqi", 0) > 150)

    sorted_regions = sorted(region_stats.items(),
                            key=lambda x: x[1]["aqi_avg"], reverse=True)
    sorted_cities  = sorted(cities_data, key=lambda x: x.get("aqi", 0), reverse=True)
    worst_region   = sorted_regions[0][0]   if sorted_regions else "N/A"
    best_region    = sorted_regions[-1][0]  if sorted_regions else "N/A"
    worst_city     = sorted_cities[0]["city"]  if sorted_cities else "N/A"
    best_city      = sorted_cities[-1]["city"] if sorted_cities else "N/A"
    top10          = sorted_cities[:10]
    best3          = sorted_cities[-3:]

    # ── Appels IA ─────────────────────────────────────────────────────
    exec_summary  = _ai_executive_summary(nat_aqi, nat_pm25, nat_no2,
                                          len(cities_data), n_alert, n_critical,
                                          worst_region, best_region, worst_city, best_city)
    nat_comment   = _ai_national_comment(sorted_regions)
    pollut_text   = _ai_pollutant_comment(nat_pm25, nat_no2, nat_o3)
    cities_text   = _ai_cities_comment(top10[:5], best3)
    recos         = _ai_recommendations(nat_aqi, nat_pm25, worst_region, n_alert, n_critical)

    # ── Graphiques ────────────────────────────────────────────────────
    img_regions = _fig_to_img(_chart_regions(sorted_regions),
                              width=15.5*cm, height=max(6*cm, len(sorted_regions)*0.55*cm))
    img_pollut  = _fig_to_img(_chart_pollutants(sorted_regions),
                              width=15.5*cm, height=8*cm)
    img_cities  = _fig_to_img(_chart_top_cities(top10),
                              width=15.5*cm, height=8*cm)

    # ── Page de couverture (canvas séparé) ────────────────────────────
    cover_buf = io.BytesIO()
    c_cov = rl_canvas.Canvas(cover_buf, pagesize=A4)
    _draw_cover(c_cov, nat_aqi, len(cities_data),
                n_alert, n_critical, nat_pm25, gen_date)
    c_cov.showPage()
    c_cov.save()

    # ── Pages de contenu (Platypus) ───────────────────────────────────
    content_buf = io.BytesIO()

    class _Doc(BaseDocTemplate):
        def __init__(self, buf, **kw):
            BaseDocTemplate.__init__(self, buf, **kw)
            frame = Frame(
                MARGIN, FTR_H + 0.4 * cm,
                PAGE_W - 2 * MARGIN,
                PAGE_H - FTR_H - HDR_H - 0.8 * cm,
                leftPadding=0, bottomPadding=0,
                rightPadding=0, topPadding=0,
            )
            self.addPageTemplates([
                PageTemplate(id="main", frames=[frame],
                             onPage=_draw_header_footer)
            ])

    doc = _Doc(content_buf, pagesize=A4,
               title="AirEka : Rapport d'Analyse Stratégique",
               author="Deepstats Consulting")
    S = _styles()
    story = []

    # ─── Section 1 : Résumé exécutif ──────────────────────────────────
    story += _section_header("1", "Résumé exécutif", S)
    story.append(Paragraph(exec_summary, S["body"]))
    story.append(Spacer(1, 10))

    # Tableau KPI 4 colonnes
    def _kpi_cell(val, label, col_hex):
        return [
            Paragraph(
                f"<font color='{col_hex}'><b>{val}</b></font>",
                ParagraphStyle("_kv", fontName="Times-Bold", fontSize=22,
                               textColor=HexColor(col_hex), alignment=TA_CENTER)),
            Paragraph(label,
                      ParagraphStyle("_kl", fontName="Times-Italic", fontSize=8.5,
                                     textColor=C_MUTED, alignment=TA_CENTER)),
        ]

    kpi_data = [[
        _kpi_cell(f"{nat_aqi:.0f}",  "AQI National",        _aqi_hex(nat_aqi)),
        _kpi_cell(f"{nat_pm25:.1f}", "PM2.5 moy. (µg/m³)",  "#c85800"),
        _kpi_cell(str(n_alert),      "Villes en alerte",    "#b8860b"),
        _kpi_cell(str(n_critical),   "Villes critiques",    "#a00000"),
    ]]
    kpi_t = Table(kpi_data, colWidths=[4.1 * cm] * 4)
    kpi_ts = TableStyle([
        ("BOX",           (0, 0), (-1, -1), 0.8, C_BORDER),
        ("INNERGRID",     (0, 0), (-1, -1), 0.4, C_BORDER),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ])
    for ci, col_h in enumerate([_aqi_hex(nat_aqi), "#c85800", "#b8860b", "#a00000"]):
        kpi_ts.add("BACKGROUND", (ci, 0), (ci, 0), _COL_LIGHT_BG.get(col_h, HexColor("#f5f5f5")))
    kpi_t.setStyle(kpi_ts)
    story.append(kpi_t)
    story.append(Spacer(1, 18))

    # ─── Section 2 : Situation nationale ─────────────────────────────
    story += _section_header("2", "Situation nationale par région", S)
    story.append(img_regions)
    story.append(Paragraph(
        "Figure 1. Classement des régions camerounaises par indice AQI moyen. "
        "Les seuils OMS (50, 100, 150) sont représentés en pointillés.",
        S["caption"]))
    story.append(Spacer(1, 8))
    story.append(_region_table(sorted_regions, S))
    story.append(Paragraph(
        "Tableau 1. Classement complet des régions par qualité de l'air moyenne. "
        "Sources : Open-Meteo CAMS · Modèles AirEka LightGBM.",
        S["caption"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph(nat_comment, S["body"]))

    # ─── Section 3 : Analyse des polluants ────────────────────────────
    story.append(PageBreak())
    story += _section_header("3", "Analyse des polluants principaux", S)
    story.append(img_pollut)
    story.append(Paragraph(
        "Figure 2. Concentrations moyennes de PM2.5, NO₂ et PM10 par région. "
        "Les lignes pointillées indiquent les seuils annuels de l'OMS (2021).",
        S["caption"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph(pollut_text, S["body"]))

    # ─── Section 4 : Villes sous surveillance ─────────────────────────
    story += _section_header("4", "Villes sous surveillance : palmarès", S)
    story.append(img_cities)
    story.append(Paragraph(
        "Figure 3. Les dix villes présentant l'indice AQI le plus élevé.",
        S["caption"]))
    story.append(Spacer(1, 8))
    story.append(_top10_table(cities_data, S))
    story.append(Paragraph(
        "Tableau 2. Détail des indicateurs de pollution pour les dix villes les plus affectées.",
        S["caption"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph(cities_text, S["body"]))

    # ─── Section 5 : Recommandations stratégiques ─────────────────────
    story.append(PageBreak())
    story += _section_header("5", "Recommandations stratégiques", S)
    story.append(Paragraph(
        f"Sur la base des données de qualité de l'air analysées (AQI national de "
        f"{nat_aqi:.0f}, {n_alert} villes en alerte dont {n_critical} en situation critique), "
        f"les recommandations suivantes sont formulées à l'attention des décideurs publics. "
        f"Elles sont classées par niveau d'urgence décroissant.",
        S["body"]))
    story.append(Spacer(1, 8))
    story.append(_reco_table(recos, S))
    story.append(Paragraph(
        "Tableau 3. Recommandations stratégiques classées par urgence. "
        "Les impacts estimés sont basés sur des données comparatives internationales.",
        S["caption"]))

    # ─── Section 6 : Note méthodologique ──────────────────────────────
    story.append(PageBreak())
    story += _section_header("6", "Note méthodologique", S)
    story.append(Paragraph(
        "La présente note synthétise les choix techniques et les sources de données "
        "utilisés dans la production de ce rapport, à l'usage des équipes techniques "
        "et des auditeurs institutionnels.",
        S["body"]))
    story.append(Spacer(1, 8))
    story.append(_methodology_table(S))

    doc.build(story)

    # ── Fusion couverture + contenu ───────────────────────────────────
    from pypdf import PdfWriter, PdfReader
    cover_buf.seek(0)
    content_buf.seek(0)
    writer = PdfWriter()
    for reader in (PdfReader(cover_buf), PdfReader(content_buf)):
        for page in reader.pages:
            writer.add_page(page)

    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()
