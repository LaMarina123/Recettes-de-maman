import streamlit as st
import json
import os
import time
import base64
import re
import html
import unicodedata
import streamlit.components.v1 as components
from io import BytesIO

try:
    from PIL import Image
    PIL_DISPO = True
except ImportError:
    PIL_DISPO = False

try:
    from fpdf import FPDF
    FPDF_DISPO = True
except ImportError:
    FPDF_DISPO = False

st.set_page_config(page_title="Mon Carnet de Recettes", page_icon="🍳", layout="centered")

# Mot de passe administrateur (modifiable ici ou via st.secrets["ADMIN_PASSWORD"])
def obtenir_mot_de_passe_admin():
    try:
        if "ADMIN_PASSWORD" in st.secrets:
            return str(st.secrets["ADMIN_PASSWORD"])
    except Exception:
        pass
    return "admin1234"

MOT_DE_PASSE_ADMIN = obtenir_mot_de_passe_admin()

# --- PALETTES DE THÈMES ---
THEMES = {
    "Terracotta & Crème (Chaleureux)": {
        "primary": "#D95D39",
        "grad_end": "#F08A5D",
        "bg": "#FFFDF9",
        "sec_bg": "#F4ECE1",
        "text": "#2B2118",
        "subtext": "#6E5D4F",
        "card_bg": "#FFFFFF",
        "border": "#E6D8C7"
    },
    "Vert Sauge & Lin (Nature)": {
        "primary": "#4A7C59",
        "grad_end": "#68A379",
        "bg": "#F9FBF9",
        "sec_bg": "#EBF2EC",
        "text": "#1E2D24",
        "subtext": "#526B5C",
        "card_bg": "#FFFFFF",
        "border": "#D1E0D4"
    },
    "Bleu Ardoise & Brume (Élégant)": {
        "primary": "#3B6998",
        "grad_end": "#5A8EC2",
        "bg": "#F8FAFC",
        "sec_bg": "#E9EFF5",
        "text": "#1E293B",
        "subtext": "#52647A",
        "card_bg": "#FFFFFF",
        "border": "#D2DFEC"
    },
    "Mode Sombre (Cuisine de nuit)": {
        "primary": "#E07A5F",
        "grad_end": "#F29E85",
        "bg": "#16181D",
        "sec_bg": "#21252D",
        "text": "#F4F4F6",
        "subtext": "#A6ADBA",
        "card_bg": "#1E2128",
        "border": "#323846"
    }
}

if "theme_choisi" not in st.session_state:
    st.session_state.theme_choisi = "Vert Sauge & Lin (Nature)"
if "admin_authentifie" not in st.session_state:
    st.session_state.admin_authentifie = False
if "admin_redirect_vue" not in st.session_state:
    st.session_state.admin_redirect_vue = None
if "admin_redirect_recette_id" not in st.session_state:
    st.session_state.admin_redirect_recette_id = None

t = THEMES[st.session_state.theme_choisi]

# --- CSS DYNAMIQUE SELON LE THÈME ---
st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700&family=Inter:wght@400;500;600&display=swap');

    .stApp {{
        background-color: {t["bg"]};
        color: {t["text"]};
        font-family: 'Inter', system-ui, sans-serif;
    }}
    .block-container {{
        max-width: 860px;
        padding-top: 2.2rem;
        padding-bottom: 4rem;
    }}
    footer {{ visibility: hidden; }}
    [data-testid="stSidebar"] {{
        background-color: {t["sec_bg"]};
        border-right: 1px solid {t["border"]};
    }}
    h1, h2, h3, h4, p, label, .stMarkdown {{
        color: {t["text"]};
    }}
    h1, h2, h3 {{
        font-family: 'Fraunces', Georgia, serif !important;
        letter-spacing: -0.01em;
        font-weight: 700 !important;
    }}
    [data-testid="stCaptionContainer"] {{
        color: {t["subtext"]};
    }}

    /* ---------- Bannière d'accueil ---------- */
    .hero {{
        position: relative;
        text-align: center;
        background: {t["sec_bg"]};
        border: 1px solid {t["border"]};
        border-radius: 26px;
        padding: 2.6rem 1.5rem 2.2rem 1.5rem;
        margin-bottom: 1.6rem;
        overflow: hidden;
    }}
    .hero::before {{
        content: "";
        position: absolute;
        top: -70px; right: -70px;
        width: 220px; height: 220px;
        border-radius: 50%;
        background: linear-gradient(135deg, {t["primary"]}, {t["grad_end"]});
        opacity: 0.18;
    }}
    .hero::after {{
        content: "";
        position: absolute;
        bottom: -90px; left: -60px;
        width: 200px; height: 200px;
        border-radius: 50%;
        background: linear-gradient(135deg, {t["grad_end"]}, {t["primary"]});
        opacity: 0.12;
    }}
    .hero .kicker {{
        position: relative;
        text-transform: uppercase;
        letter-spacing: 0.22em;
        font-size: 0.72rem;
        font-weight: 600;
        color: {t["primary"]};
    }}
    .hero h1 {{
        position: relative;
        font-size: 2.7rem;
        line-height: 1.1;
        margin: 0.5rem 0 0.6rem 0;
        padding: 0;
        color: {t["text"]};
    }}
    .hero p {{
        position: relative;
        max-width: 32rem;
        margin: 0 auto;
        color: {t["subtext"]};
        font-size: 1.02rem;
    }}
    .hero .ornement {{
        position: relative;
        color: {t["primary"]};
        letter-spacing: 0.7em;
        margin-top: 1rem;
        font-size: 0.8rem;
    }}
    .hero .stats {{
        position: relative;
        margin-top: 1.1rem;
    }}

    /* ---------- Pastilles ---------- */
    .chip {{
        display: inline-block;
        padding: 0.18rem 0.7rem;
        margin: 0 0.35rem 0.3rem 0;
        border-radius: 999px;
        background: {t["card_bg"]};
        border: 1px solid {t["border"]};
        color: {t["subtext"]};
        font-size: 0.8rem;
        font-weight: 500;
    }}
    .chip-primary {{
        background: {t["primary"]};
        border-color: {t["primary"]};
        color: #FFFFFF;
    }}

    /* ---------- Titres de section ---------- */
    .section-titre {{
        font-family: 'Fraunces', Georgia, serif;
        font-size: 1.45rem;
        font-weight: 700;
        color: {t["text"]};
        margin: 1.4rem 0 0.2rem 0;
    }}
    .section-titre::after {{
        content: "";
        display: block;
        width: 46px; height: 3px;
        margin-top: 6px;
        border-radius: 3px;
        background: {t["primary"]};
    }}

    /* ---------- Cartes ---------- */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: {t["card_bg"]};
        border-color: {t["border"]} !important;
        border-radius: 18px !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
    }}
    .cat-icone {{
        height: 96px;
        margin: 0.3rem 0 0.5rem 0;
        display: flex; align-items: center; justify-content: center;
    }}
    .cat-icone img {{
        max-height: 96px;
        max-width: 70%;
        object-fit: contain;
    }}
    .cat-emoji {{
        width: 84px; height: 84px;
        margin: 0;
        border-radius: 50%;
        background: {t["sec_bg"]};
        border: 1px solid {t["border"]};
        display: flex; align-items: center; justify-content: center;
        font-size: 2.5rem;
    }}
    .cat-nom {{
        display: flex; align-items: center; justify-content: center;
        min-height: 2.8rem;
        text-align: center;
        line-height: 1.15;
        font-family: 'Fraunces', Georgia, serif;
        font-size: 1.2rem;
        font-weight: 700;
        color: {t["text"]};
    }}
    .cat-nb {{
        text-align: center;
        color: {t["subtext"]};
        font-size: 0.85rem;
        margin-bottom: 0.6rem;
    }}
    .carte-titre {{
        font-family: 'Fraunces', Georgia, serif;
        font-size: 1.25rem;
        font-weight: 700;
        color: {t["text"]};
        margin-bottom: 0.3rem;
        line-height: 1.2;
    }}
    .carte-sous-titre {{
        color: {t["subtext"]};
        font-size: 0.88rem;
        font-style: italic;
        margin-bottom: 0.4rem;
    }}

    /* ---------- Page recette ---------- */
    .recette-sous-titre {{
        color: {t["subtext"]};
        font-style: italic;
        margin: -0.3rem 0 0.7rem 0;
    }}
    .etape {{
        display: flex;
        gap: 0.9rem;
        align-items: flex-start;
        background: {t["card_bg"]};
        border: 1px solid {t["border"]};
        border-radius: 16px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.65rem;
        line-height: 1.55;
        color: {t["text"]};
    }}
    .etape-num {{
        flex: 0 0 2rem;
        height: 2rem;
        border-radius: 50%;
        background: linear-gradient(135deg, {t["primary"]}, {t["grad_end"]});
        color: #FFFFFF;
        font-weight: 700;
        font-size: 0.9rem;
        display: flex; align-items: center; justify-content: center;
    }}
    .etape-txt strong {{
        color: {t["primary"]};
    }}

    /* ---------- Boutons ---------- */
    div.stButton > button,
    div.stDownloadButton > button,
    div[data-testid="stFormSubmitButton"] > button {{
        border-radius: 999px;
        font-weight: 600;
        padding: 0.55rem 1.1rem;
        border: 1px solid {t["border"]};
        transition: all 0.2s ease;
    }}
    div.stButton > button p {{
        font-size: 1rem !important;
    }}
    div.stButton > button:hover,
    div.stDownloadButton > button:hover,
    div[data-testid="stFormSubmitButton"] > button:hover {{
        transform: translateY(-2px);
        border-color: {t["primary"]};
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.08);
    }}
    div.stButton > button[kind="primary"],
    div.stButton > button[data-testid="stBaseButton-primary"],
    div.stDownloadButton > button[kind="primary"],
    div.stDownloadButton > button[data-testid="stBaseButton-primary"],
    div[data-testid="stFormSubmitButton"] > button[kind="primary"],
    div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"] {{
        background: linear-gradient(135deg, {t["primary"]} 0%, {t["grad_end"]} 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
    }}
    div.stButton > button[kind="primary"] *,
    div.stButton > button[data-testid="stBaseButton-primary"] *,
    div.stDownloadButton > button[kind="primary"] *,
    div.stDownloadButton > button[data-testid="stBaseButton-primary"] *,
    div[data-testid="stFormSubmitButton"] > button[kind="primary"] *,
    div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"] * {{
        color: #FFFFFF !important;
    }}
    [data-testid="stImage"] img {{
        border-radius: 14px;
        box-shadow: 0 3px 8px rgba(0, 0, 0, 0.08);
        object-fit: cover;
    }}
    div[data-testid="stHorizontalBlock"] .grad-btn-wrap button {{
        padding: 0.45rem 0.2rem !important;
        line-height: 1.2 !important;
        font-size: 0.85rem !important;
        border-radius: 14px !important;
        min-height: 54px !important;
    }}
</style>
""", unsafe_allow_html=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FICHIER_JSON = os.path.join(BASE_DIR, "recettes.json")

# Dossier des photos (au même niveau que app.py)
IMAGES_DIR = os.path.join(BASE_DIR, "images")
try:
    os.makedirs(IMAGES_DIR, exist_ok=True)
except Exception:
    pass

def _cle_nom_fichier(nom):
    """Nom normalisé (minuscules, sans accents) pour comparer des noms de fichiers."""
    n = unicodedata.normalize("NFKD", nom.replace("œ", "oe").replace("Œ", "oe"))
    return "".join(c for c in n if not unicodedata.combining(c)).lower()

def chercher_image_locale(nom_fichier):
    """Cherche une image dans le dossier images/, puis à côté de app.py.
    La comparaison ignore majuscules et accents (utile avec les noms créés sur Mac)."""
    cle = _cle_nom_fichier(nom_fichier)
    for dossier in (IMAGES_DIR, BASE_DIR):
        try:
            fichiers = os.listdir(dossier)
        except Exception:
            continue
        for f in fichiers:
            if _cle_nom_fichier(f) == cle:
                chemin = os.path.join(dossier, f)
                if os.path.isfile(chemin) and image_est_valide(chemin):
                    return chemin
    return None

CATEGORIES_CONFIG = {
    "Cocktail - Boissons": "🍹",
    "Apéro": "🥂",
    "Entrées": "🥗",
    "Plats consistants": "🍲",
    "Desserts": "🍰",
    "Petites gourmandises": "🍪"
}
CATEGORIES = list(CATEGORIES_CONFIG.keys())

# Sous-catégories : {catégorie: {nom de la sous-catégorie: icône}}
SOUS_CATEGORIES = {
    "Entrées": {"Potages": "🍲"},
    "Plats consistants": {"Viandes": "🥩", "Poissons": "🐟", "Sauces": "🥣"}
}

# Rangement automatique des recettes existantes (uniquement si aucune sous-catégorie n'a encore été choisie)
SOUS_CATEGORIES_AUTO = [
    ("béchamel", "Sauces"),
    ("blanquette", "Viandes"),
    ("bourguignon", "Viandes"),
    ("pain de viande", "Viandes"),
    ("tomates farcies", "Viandes"),
    ("cabillaud", "Poissons"),
    ("potage", "Potages"),
    ("soupe", "Potages"),
]

def appliquer_sous_categories_auto(donnees):
    for r in donnees:
        if "sous_categorie" in r:
            continue
        titre = r.get("titre", "").lower()
        for mot, sc in SOUS_CATEGORIES_AUTO:
            if mot in titre:
                r["sous_categorie"] = sc
                break
    return donnees
OPTIONS_SOUS_CAT = ["Aucune"] + [sc for liste in SOUS_CATEGORIES.values() for sc in liste]

def valider_sous_categorie(cat, sous_cat):
    """Renvoie la sous-catégorie seulement si elle appartient bien à la catégorie."""
    return sous_cat if sous_cat in SOUS_CATEGORIES.get(cat, {}) else ""

# Logos personnalisés (détection automatique dans le dossier de app.py)
CATEGORIES_LOGOS = {
    "Apéro": ["apero.png", "Apero.png", "Apéro.png", "apéro.png", "apero.jpg", "Apero.jpg"],
    "Entrées": ["Entrees.png", "Entrées.png", "entree.png", "entrees.png"],
    "Plats consistants": ["Plats_consistants.png", "plats_consistants.png"],
    "Desserts": ["dessert.png", "Desserts.png", "Dessert.png"],
    "Petites gourmandises": ["Petites_gourmandises.png", "petites_gourmandises.png", "gourmandises.png"],
    "Cocktail - Boissons": ["Cocktail_Boissons.png", "cocktail_boissons.png", "cocktail-boissons.png", "Cocktails.png", "cocktails.png", "cocktail.png", "Boissons.png", "boissons.png"]
}

# Photos locales automatiques par recette (détection dans le dossier de app.py)
RECETTES_IMAGES_LOCALES = {
    1: ["galettes.png", "galette_de_maman.png", "galette.png", "galettes_maman.png", "galettes.jpg", "galette.jpg"],
    2: ["mousse.png", "mousse_au_chocolat.png", "mousse-au-chocolat.png", "mousse.jpg"],
    3: ["tarte-pommes.png", "tarte_pommes.png", "tarte_aux_pommes.png", "tarte-aux-pommes.png", "tarte-pommes.jpg"],
    4: ["brioche.png", "brioche_aux_pepites_de_chocolat.png", "brioche-aux-pepites-de-chocolat.png", "brioche.jpg"],
    5: ["pain_d_epices.png", "pain-d-epices.png", "pain_d_epices.jpg", "pain-d-epices.jpg", "pain-epice.png", "pain-epice_2.png"],
    6: ["sable_breton.png", "sable-breton.png", "sablé-breton.png", "sablé-breton.png", "sable_breton.jpg", "sable-breton.jpg"],
    7: ["gateau_yaourt.png", "gateau_au_yaourt.png", "gateau-yaourt.png", "gateau-au-yaourt.png", "gateau_yaourt.jpg", "gateau_au_yaourt.jpg"],
    8: ["pirochkis.png", "pirochkis_de_babushka.png", "pirochkis-de-babushka.png", "pirochkis.jpg", "piroshkis.png", "piroshkis.jpg"]
}

# Mot présent dans le titre -> noms de photos possibles (dans images/ ou à côté de app.py)
MOTS_CLES_IMAGES = [
    ("parmentier", ["Hachis-Parmentier.png", "hachis_parmentier.png", "hachis-parmentier.jpg"]),
    ("blanquette", ["blanquette.png", "blanquette.jpg", "blanquette-de-veau.png"]),
    ("mimosa", ["oeuf-mimosa.png", "oeufs-mimosa.png", "oeuf-mimosa.jpg", "oeufs-mimosa.jpg"]),
    ("saumon", ["roule-saumon.png", "roules-saumon.png", "roule-saumon.jpg"]),
    ("oignon", ["soupe-oignon.png", "soupe-a-l-oignon.png", "soupe-oignon.jpg"]),
    ("pizza", ["Pizza-sticks.png", "pizza-sticks.jpg"]),
    ("cocotte", ["oeuf-cocotte.png", "oeuf-cocotte.jpg", "oeufs-cocotte.png"]),
    ("bourguignon", ["boeuf_bourguignon.png", "boeuf-bourguignon.png", "boeuf_bourguignon.jpg"]),
    ("truffe", ["truffes.png", "truffes_au_chocolat.png", "truffes-au-chocolat.png", "truffes.jpg", "truffes_au_chocolat.jpg"]),
    ("ice tea", ["ice-tea.png", "ice_tea.png", "ice-tea.jpg", "ice_tea.jpg", "the-glace.png", "the_glace.png"]),
    ("fondue", ["fondue-fromage.png", "fondue_fromage.png", "fondue-au-fromage.png", "fondue.png", "fondue-fromage.jpg"]),
    ("champignon", ["potage-champignon.png", "potage-champignons.png", "potage_champignons.png", "potage-aux-champignons.png", "potage-champignon.jpg"]),
    ("béchamel", ["bechamel.png", "bechamel-claire.png", "bechamel_claire.png", "bechamel.jpg"]),
    ("cresson", ["potage-cresson.png", "potage_cresson.png", "potage-veloute-de-cresson.png", "potage-cresson.jpg"]),
]

def trouver_logo_categorie(cat):
    fichiers = CATEGORIES_LOGOS.get(cat, [])
    for nom_fichier in fichiers:
        chemin = chercher_image_locale(nom_fichier)
        if chemin:
            return chemin
    return None

def image_est_valide(chemin_ou_data):
    if not chemin_ou_data:
        return False
    if isinstance(chemin_ou_data, str) and chemin_ou_data.startswith("data:"):
        return True
    if not PIL_DISPO:
        return True
    try:
        with Image.open(chemin_ou_data) as img:
            img.verify()
        return True
    except Exception:
        return False

def obtenir_image_recette(recette):
    if recette.get("image"):
        img_val = recette["image"]
        if isinstance(img_val, str) and not img_val.startswith("data:"):
            chemin_direct = os.path.join(BASE_DIR, img_val)
            if os.path.exists(chemin_direct) and image_est_valide(chemin_direct):
                return chemin_direct
            chemin_dossier = chercher_image_locale(os.path.basename(img_val))
            if chemin_dossier:
                return chemin_dossier
        else:
            return img_val

    rid = recette.get("id")
    candidats = list(RECETTES_IMAGES_LOCALES.get(rid, []))

    titre_lower = recette.get("titre", "").lower()
    if "mousse au chocolat" in titre_lower:
        candidats.extend(RECETTES_IMAGES_LOCALES[2])
    elif "tarte aux pommes" in titre_lower:
        candidats.extend(RECETTES_IMAGES_LOCALES[3])
    elif "galette" in titre_lower:
        candidats.extend(RECETTES_IMAGES_LOCALES[1])
    elif "brioche" in titre_lower:
        candidats.extend(RECETTES_IMAGES_LOCALES[4])
    elif "sablé breton" in titre_lower or "sable breton" in titre_lower or "sablé" in titre_lower or "sable" in titre_lower:
        candidats.extend(RECETTES_IMAGES_LOCALES[6])
    elif "pain d'épices" in titre_lower or "pain d'epices" in titre_lower:
        candidats.extend(RECETTES_IMAGES_LOCALES[5])
    elif "gâteau au yaourt" in titre_lower or "gateau au yaourt" in titre_lower or "yaourt" in titre_lower:
        candidats.extend(RECETTES_IMAGES_LOCALES[7])
    elif "pirochkis" in titre_lower or "piroshkis" in titre_lower:
        candidats.extend(RECETTES_IMAGES_LOCALES[8])

    for mot_cle, noms in MOTS_CLES_IMAGES:
        if mot_cle in titre_lower:
            candidats.extend(noms)

    titre_ascii = unicodedata.normalize("NFKD", titre_lower.replace("œ", "oe"))
    titre_ascii = "".join(c for c in titre_ascii if not unicodedata.combining(c))
    titre_norm = re.sub(r"[^a-z0-9]+", "_", titre_ascii).strip("_")
    titre_tiret = re.sub(r"[^a-z0-9]+", "-", titre_ascii).strip("-")
    for base_nom in {titre_norm, titre_tiret}:
        if base_nom:
            candidats.extend([f"{base_nom}.png", f"{base_nom}.jpg", f"{base_nom}.jpeg"])

    for nom_fichier in candidats:
        chemin = chercher_image_locale(nom_fichier)
        if chemin:
            return chemin
    return None

def format_qty(val, unit=""):
    if val == 0:
        return unit.strip()
    arrondi = max(1, round(float(val)))
    return f"{arrondi} {unit}".strip()

def image_vers_base64(uploaded_file):
    """Convertit une photo envoyée en texte base64, en la réduisant (900 px max, JPEG)
    pour garder recettes.json léger."""
    if uploaded_file is None:
        return None
    bytes_data = uploaded_file.getvalue()
    mime = uploaded_file.type or "image/jpeg"
    if PIL_DISPO:
        try:
            from PIL import ImageOps
            im = ImageOps.exif_transpose(Image.open(BytesIO(bytes_data)))
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                fond = Image.new("RGB", im.size, (255, 255, 255))
                fond.paste(im, mask=im.split()[-1])
                im = fond
            else:
                im = im.convert("RGB")
            im.thumbnail((900, 900))
            tampon = BytesIO()
            im.save(tampon, "JPEG", quality=75, optimize=True)
            bytes_data = tampon.getvalue()
            mime = "image/jpeg"
        except Exception:
            pass
    b64 = base64.b64encode(bytes_data).decode()
    return f"data:{mime};base64,{b64}"

def extraire_minutes(temps_str):
    if not temps_str:
        return None
    s = temps_str.lower()
    if "nuit" in s or "jour" in s or "repos" in s:
        return 999
    heures = 0
    minutes = 0
    match_h = re.search(r"(\d+)\s*h", s)
    if match_h:
        heures = int(match_h.group(1))
    match_m = re.search(r"(\d+)\s*(?:min|m\b)", s)
    if match_m:
        minutes = int(match_m.group(1))
    total = heures * 60 + minutes
    return total if total > 0 else None

def nettoyer_texte_pdf(texte):
    propre = texte.replace("**", "").replace("*", "")
    propre = propre.replace("œ", "oe").replace("Œ", "OE").replace("’", "'")
    return propre.encode("latin-1", "ignore").decode("latin-1").strip()

def generer_pdf_recette(recette, ratio, label_portion):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(74, 124, 89)
    pdf.cell(0, 12, nettoyer_texte_pdf(recette["titre"]), ln=True)

    pdf.set_font("Helvetica", "I", 10)
    pdf.set_text_color(100, 100, 100)
    if recette.get("sous_titre"):
        pdf.cell(0, 6, nettoyer_texte_pdf(recette["sous_titre"]), ln=True)
    infos = f"Categorie : {recette['categorie']}  |  Temps : {recette['temps']}  |  Portion : {label_portion}"
    pdf.cell(0, 7, nettoyer_texte_pdf(infos), ln=True)
    pdf.ln(4)

    img_source = obtenir_image_recette(recette)
    if img_source:
        try:
            if isinstance(img_source, str) and img_source.startswith("data:") and "," in img_source:
                header, b64data = img_source.split(",", 1)
                img_bytes = base64.b64decode(b64data)
                ext = "PNG" if "png" in header.lower() else "JPG"
                img_stream = BytesIO(img_bytes)
                pdf.image(img_stream, x=150, y=15, w=45, type=ext)
            elif os.path.exists(img_source):
                pdf.image(img_source, x=150, y=15, w=45)
        except Exception:
            pass

    pdf.set_draw_color(220, 220, 220)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(30, 45, 36)
    pdf.cell(0, 8, "Ingredients :", ln=True)
    pdf.set_font("Helvetica", "", 11)
    for ing in recette["ingredients"]:
        if ing["qte"] > 0:
            qte_f = format_qty(ing["qte"] * ratio, ing["unite"])
            ligne = f"- {qte_f} {ing['nom']}".strip()
        else:
            ligne = f"- {ing['unite']} {ing['nom']}".strip()
        pdf.cell(0, 6, nettoyer_texte_pdf(ligne), ln=True)

    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "Preparation :", ln=True)
    pdf.set_font("Helvetica", "", 11)
    for i, etape in enumerate(recette["etapes"], 1):
        pdf.multi_cell(0, 6, nettoyer_texte_pdf(f"{i}. {etape}"))
        pdf.ln(2)

    return bytes(pdf.output())

def generer_html_imprimable(recette, ratio, label_portion):
    ings_html = ""
    for ing in recette["ingredients"]:
        if ing["qte"] > 0:
            qte_f = format_qty(ing["qte"] * ratio, ing["unite"])
            ings_html += f"<li><strong>{qte_f}</strong> {ing['nom']}</li>"
        else:
            ings_html += f"<li>{ing['unite']} {ing['nom']}</li>"

    etapes_html = "".join(f"<li>{e.replace('**', '')}</li>" for e in recette["etapes"])
    img_source = obtenir_image_recette(recette)
    img_src_html = ""
    if img_source:
        if isinstance(img_source, str) and img_source.startswith("data:"):
            img_src_html = img_source
        elif os.path.exists(img_source):
            try:
                with open(img_source, "rb") as f_img:
                    b64 = base64.b64encode(f_img.read()).decode()
                ext = "png" if img_source.lower().endswith(".png") else "jpeg"
                img_src_html = f"data:image/{ext};base64,{b64}"
            except Exception:
                pass
    img_html = f'<img src="{img_src_html}" style="max-width:160px;border-radius:10px;float:right;margin-left:15px;">' if img_src_html else ""

    return f"""
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <title>{recette['titre']}</title>
        <style>
            body {{ font-family: Arial, sans-serif; color: #1E2D24; max-width: 750px; margin: 30px auto; line-height: 1.5; }}
            h1 {{ color: #4A7C59; border-bottom: 2px solid #D1E0D4; padding-bottom: 8px; }}
            .meta {{ color: #526B5C; font-size: 0.95em; margin-bottom: 20px; }}
            h2 {{ color: #1E2D24; margin-top: 25px; }}
            ul, ol {{ padding-left: 20px; }}
            li {{ margin-bottom: 6px; }}
            @media print {{ body {{ margin: 10px; }} }}
        </style>
    </head>
    <body onload="window.print()">
        {img_html}
        <h1>{recette['titre']}</h1>
        <div class="meta">
            <strong>Catégorie :</strong> {recette['categorie']} |
            <strong>Temps :</strong> {recette['temps']} |
            <strong>Quantité :</strong> {label_portion}
        </div>
        <h2>Ingrédients</h2>
        <ul>{ings_html}</ul>
        <h2>Préparation</h2>
        <ol>{etapes_html}</ol>
    </body>
    </html>
    """

def donnees_par_defaut():
    return [
        {
            "id": 1,
            "categorie": "Petites gourmandises",
            "titre": "Galette de Maman",
            "sous_titre": "",
            "temps": "Repos 1 nuit + 1m30 / fournée",
            "base_qte": 1000,
            "base_unite": "gr",
            "minuteur_secondes": 90,
            "image": None,
            "ingredients": [
                {"qte": 1000, "unite": "g", "nom": "de farine fermentante"},
                {"qte": 10, "unite": "œufs", "nom": "(blancs et jaunes séparés)"},
                {"qte": 700, "unite": "g", "nom": "de sucre"},
                {"qte": 750, "unite": "g", "nom": "de beurre fondu"},
                {"qte": 1, "unite": "bonne tasse", "nom": "de lait"},
                {"qte": 1, "unite": "pincée", "nom": "de sel"},
                {"qte": 2, "unite": "cuillères", "nom": "d'huile"}
            ],
            "etapes": [
                "**Préparer les œufs :** Séparer les blancs d'œufs des jaunes et battre les blancs en neige.",
                "**Mélanger la pâte :** Incorporer tous les éléments ensemble en ajoutant le beurre fondu petit à petit.",
                "**Alléger :** Terminer en incorporant délicatement les blancs battus en neige.",
                "**Repos :** Laisser reposer la pâte **une nuit si possible** dans un endroit pas trop froid.",
                "**Cuisson :** Compter **1 minute 30** entre chaque galette, montre en main *(déterminé par Maman)*."
            ]
        },
        {
            "id": 2,
            "categorie": "Desserts",
            "titre": "Mousse au chocolat",
            "sous_titre": "",
            "temps": "15 min",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 0,
            "image": None,
            "ingredients": [
                {"qte": 200, "unite": "g", "nom": "de chocolat noir"},
                {"qte": 6, "unite": "œufs", "nom": ""},
                {"qte": 1, "unite": "pincée", "nom": "de sel"}
            ],
            "etapes": [
                "Faire fondre le chocolat au bain-marie.",
                "Incorporer les jaunes d'œufs.",
                "Monter les blancs en neige et les mélanger délicatement."
            ]
        },
        {
            "id": 3,
            "categorie": "Desserts",
            "titre": "Tarte aux pommes",
            "sous_titre": "Pâte sans rouleau ni repos (moule 28 cm) - faite en 5 min chrono",
            "temps": "5 min",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 0,
            "image": None,
            "ingredients": [
                {"qte": 150, "unite": "g", "nom": "de farine (2 pots)"},
                {"qte": 75, "unite": "g", "nom": "de beurre"},
                {"qte": 60, "unite": "ml", "nom": "d'eau (½ pot)"},
                {"qte": 0, "unite": "¼ de sachet", "nom": "de levure (1 toute petite cuillère à café)"},
                {"qte": 3, "unite": "c. à soupe", "nom": "de sucre (cassonade ou 1 sachet de sucre vanillé)"},
                {"qte": 4, "unite": "grosses", "nom": "pommes"},
                {"qte": 1, "unite": "petit pot", "nom": "de compote (sans sucre ajouté, nature)"}
            ],
            "etapes": [
                "Dans une casserole, faire fondre le beurre avec l'eau.",
                "À ébullition, verser d'un coup la levure et couper le feu : cela forme une mousse.",
                "Mélanger à la spatule et verser toute la farine jusqu'à ce que la préparation se détache des bords et forme un pâton homogène.",
                "Ajouter le sucre (facultatif) et mélanger à nouveau.",
                "Laisser refroidir quelques minutes.",
                "Dans le moule à tarte (non beurré), placer le pâton. À l'aide de la paume de la main, écraser doucement la pâte et l'étaler sur toute la surface.",
                "Remonter légèrement la pâte sur les bords du moule à l'aide des doigts et lisser avec la paume.",
                "Garnir le fond de tarte avec la compote puis disposer les pommes coupées en lamelles avant d'enfourner."
            ]
        },
        {
            "id": 4,
            "categorie": "Petites gourmandises",
            "titre": "Brioche aux pépites de chocolat",
            "sous_titre": "Fait maison moelleux au mascarpone",
            "temps": "Repos 1h30 + 18 min cuisson",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 1080,
            "image": None,
            "ingredients": [
                {"qte": 320, "unite": "g", "nom": "de farine (4 pots)"},
                {"qte": 125, "unite": "g", "nom": "de mascarpone"},
                {"qte": 10, "unite": "g", "nom": "de levure fraîche"},
                {"qte": 60, "unite": "ml", "nom": "de lait (½ pot)"},
                {"qte": 60, "unite": "g", "nom": "de sucre (½ pot)"},
                {"qte": 2, "unite": "œufs", "nom": ""},
                {"qte": 100, "unite": "g", "nom": "de chocolat noir (½ tablette hachée grossièrement)"}
            ],
            "etapes": [
                "**Préparer la base :** Dans un bol, verser la farine, la levure émiettée et le sucre.",
                "**Incorporer les liquides :** Ajouter le lait, les œufs et le mascarpone, puis mélanger pour obtenir une pâte bien homogène.",
                "**Pétrir :** Pétrir la pâte une bonne dizaine de minutes (au robot ou à la main) jusqu'à ce qu'elle devienne élastique pour une mie aérée et moelleuse.",
                "**Ajouter le chocolat :** Hacher grossièrement le chocolat noir en petits morceaux et les incorporer à la pâte. Bien mélanger.",
                "**Façonner :** Former 6 boules (avec les mains légèrement huilées ou humidifiées si la pâte colle) et les disposer dans un moule à gâteau préalablement beurré.",
                "**Pousse :** Couvrir et laisser gonfler environ **1 h 30** dans un endroit tiède.",
                "**Cuisson :** Préchauffer le four à **180 °C**. Badigeonner éventuellement la surface d'un peu de lait pour la dorure, baisser le four à **160 °C** et enfourner **15 à 20 minutes**.",
                "**Repos avant démoulage :** Laisser refroidir dans le moule au moins **15 minutes** avant de démouler (couvrir encore tiède pour conserver tout le moelleux)."
            ]
        },
        {
            "id": 5,
            "categorie": "Petites gourmandises",
            "titre": "Pain d'épices",
            "sous_titre": "Meilleur ! (moule 5 x 5 x 22 cm)",
            "temps": "25 min cuisson",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 1500,
            "image": None,
            "ingredients": [
                {"qte": 90, "unite": "g", "nom": "de miel (½ pot environ)"},
                {"qte": 50, "unite": "g", "nom": "de beurre"},
                {"qte": 50, "unite": "g", "nom": "de sucre (entre 40 et 60 g, si possible vergeoise ou cassonade, ⅓ ou ½ pot)"},
                {"qte": 150, "unite": "g", "nom": "de farine (2 pots)"},
                {"qte": 60, "unite": "ml", "nom": "de lait (½ pot)"},
                {"qte": 2, "unite": "jaunes", "nom": "d'œufs"},
                {"qte": 1, "unite": "c. à café bombée", "nom": "d'épices à pain d'épices"},
                {"qte": 0, "unite": "½ sachet", "nom": "de levure chimique"}
            ],
            "etapes": [
                "**Préchauffage & moule :** Préchauffer le four à **180 °C**. Beurrer et fariner un moule à gâteau assez étroit, type moule à cake (5 x 5 x 22 cm).",
                "**Base :** Dans un saladier, mélanger le beurre, le miel et le sucre.",
                "**Faire fondre :** Faire fondre l'ensemble au micro-ondes (3-4 minutes, à faible puissance) ou dans une casserole à feu très doux. Le beurre doit juste être fondu, inutile de faire chauffer. Bien mélanger.",
                "**Incorporer :** Ajouter le lait, les jaunes d'œufs et les épices, puis terminer en versant la farine et la levure.",
                "**Mélanger :** Bien mélanger pour obtenir une pâte homogène, puis verser dans le moule.",
                "**Cuisson :** Enfourner et réduire la température du four à **160 °C**. Compter **25 minutes** de cuisson. Si possible, couvrir la surface avec une plaque ou du papier aluminium pour garder le moelleux sans former une croûte épaisse.",
                "**Repos & conservation :** Attendre une dizaine de minutes avant de démouler le gâteau. Une fois refroidi, le conserver dans une boîte fermée (ou une feuille d'aluminium) pour éviter qu'il ne se dessèche."
            ]
        },
        {
            "id": 6,
            "categorie": "Petites gourmandises",
            "titre": "Sablé Breton",
            "sous_titre": "Pour environ 8 à 10 sablés (emporte-pièce 6 à 8 cm)",
            "temps": "30 min repos + 16 min cuisson",
            "base_qte": 9,
            "base_unite": " sablés",
            "minuteur_secondes": 960,
            "image": None,
            "ingredients": [
                {"qte": 100, "unite": "g", "nom": "de beurre salé mou"},
                {"qte": 80, "unite": "g", "nom": "de sucre en poudre"},
                {"qte": 2, "unite": "jaunes", "nom": "d'œufs"},
                {"qte": 130, "unite": "g", "nom": "de farine blanche"},
                {"qte": 0, "unite": "½ sachet", "nom": "de baking"}
            ],
            "etapes": [
                "**Blanchir :** Fouettez les jaunes d'œufs avec le sucre jusqu'à ce que le mélange blanchisse et devienne légèrement mousseux.",
                "**Crémer :** Ajoutez le beurre salé mou et mélangez pour obtenir une texture homogène.",
                "**Incorporer :** Ajoutez la farine, ½ sachet de baking, puis mélangez brièvement sans trop travailler la pâte.",
                "**Repos :** Étalez la pâte entre deux feuilles de papier cuisson (sur environ 8 mm à 1 cm d'épaisseur) et placez au réfrigérateur au moins **30 minutes à 1 heure** (voire au congélateur **10–15 min**).",
                "**Découpage :** Détaillez des disques à l'emporte-pièce (environ 6 à 8 cm de diamètre). Gardez les emporte-pièces autour des sablés pendant la cuisson si vous voulez des bords bien droits.",
                "**Cuisson :** Enfournez à **170 °C** pendant **15 à 17 minutes** jusqu'à ce qu'ils soient bien dorés.",
                "**Refroidissement :** Laissez refroidir avant de les manipuler ou de les retirer des cercles, car ils sont très friables à la sortie du four."
            ]
        },
        {
            "id": 7,
            "categorie": "Petites gourmandises",
            "titre": "Gâteau au yaourt",
            "sous_titre": "Moule à manqué (Ø 20 cm)",
            "temps": "30 min cuisson",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 1800,
            "image": None,
            "ingredients": [
                {"qte": 2, "unite": "œufs", "nom": ""},
                {"qte": 160, "unite": "g", "nom": "de sucre roux"},
                {"qte": 80, "unite": "g", "nom": "d'huile de tournesol"},
                {"qte": 1, "unite": "yaourt", "nom": "nature"},
                {"qte": 160, "unite": "g", "nom": "de farine blanche"},
                {"qte": 1, "unite": "sachet", "nom": "de baking"}
            ],
            "etapes": [
                "**Préchauffage :** Préchauffer le four à **180 °C**.",
                "**Blanchir :** Mélanger les 2 œufs et les 160 g de sucre roux.",
                "**Incorporer les liquides :** Ajouter les 80 g d'huile de tournesol et le yaourt nature, puis mélanger.",
                "**Incorporer les secs :** Ajouter les 160 g de farine blanche et le sachet de baking, puis mélanger.",
                "**Préparer le moule :** Mettre une feuille de papier sulfurisé dans un moule à manqué (**Ø 20 cm**).",
                "**Cuisson :** Transvaser le contenu dans le moule à manqué et enfourner pendant **30 min à 180 °C**."
            ]
        },
        {
            "id": 9,
            "categorie": "Plats consistants",
            "titre": "Blanquette de veau",
            "sous_titre": "Le plat du dimanche de grand-mère",
            "temps": "2 h",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 5400,
            "image": None,
            "ingredients": [
                {"qte": 1200, "unite": "g", "nom": "de veau à blanquette (épaule ou poitrine)"},
                {"qte": 2, "unite": "", "nom": "carottes"},
                {"qte": 2, "unite": "", "nom": "oignons"},
                {"qte": 1, "unite": "", "nom": "bouquet garni"},
                {"qte": 1, "unite": "", "nom": "clou de girofle"},
                {"qte": 1, "unite": "l", "nom": "d'eau"},
                {"qte": 250, "unite": "g", "nom": "de champignons de Paris"},
                {"qte": 40, "unite": "g", "nom": "de beurre"},
                {"qte": 40, "unite": "g", "nom": "de farine"},
                {"qte": 2, "unite": "", "nom": "jaunes d'œufs"},
                {"qte": 10, "unite": "cl", "nom": "de crème fraîche épaisse"},
                {"qte": 1, "unite": "", "nom": "citron (le jus)"},
                {"qte": 0, "unite": "", "nom": "Sel, poivre et noix de muscade"},
                {"qte": 0, "unite": "", "nom": "Riz blanc pour accompagner"}
            ],
            "etapes": [
                "**Préparer la viande :** Couper le veau en morceaux et les mettre dans une grande cocotte avec l'eau froide. Porter doucement à ébullition et écumer.",
                "**Parfumer :** Ajouter les carottes en rondelles, un oignon piqué du clou de girofle, le bouquet garni, du sel et du poivre.",
                "**Mijoter :** Couvrir et laisser cuire à feu doux **1 h 30**, jusqu'à ce que la viande soit très tendre.",
                "**Champignons :** Pendant ce temps, faire revenir les champignons émincés dans un peu de beurre avec quelques gouttes de citron.",
                "**Sauce :** Filtrer le bouillon et en garder 1 litre. Dans une casserole, faire fondre le beurre, ajouter la farine, puis verser le bouillon petit à petit en fouettant. Laisser épaissir 10 min.",
                "**Liaison :** Hors du feu, mélanger les jaunes d'œufs et la crème, puis les verser dans la sauce en fouettant. Ajouter le jus de citron et une pointe de muscade.",
                "**Assembler :** Remettre la viande, les carottes et les champignons dans la sauce, réchauffer doucement sans bouillir et servir avec du riz.",
                "**Astuce de grand-mère :** Ne laissez jamais bouillir la sauce après avoir ajouté les jaunes d'œufs, sinon elle tourne."
            ]
        },
        {
            "id": 10,
            "categorie": "Plats consistants",
            "titre": "Bœuf bourguignon",
            "sous_titre": "Mijoté lentement, comme chez Mamie",
            "temps": "3 h",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 9000,
            "image": None,
            "ingredients": [
                {"qte": 1200, "unite": "g", "nom": "de bœuf à braiser (paleron ou jumeau)"},
                {"qte": 150, "unite": "g", "nom": "de lardons fumés"},
                {"qte": 3, "unite": "", "nom": "carottes"},
                {"qte": 2, "unite": "", "nom": "oignons"},
                {"qte": 2, "unite": "gousses", "nom": "d'ail"},
                {"qte": 75, "unite": "cl", "nom": "de vin rouge corsé"},
                {"qte": 25, "unite": "cl", "nom": "de bouillon de bœuf"},
                {"qte": 2, "unite": "c. à soupe", "nom": "de farine"},
                {"qte": 1, "unite": "", "nom": "bouquet garni"},
                {"qte": 250, "unite": "g", "nom": "de champignons de Paris"},
                {"qte": 2, "unite": "c. à soupe", "nom": "d'huile"},
                {"qte": 0, "unite": "", "nom": "Sel et poivre"},
                {"qte": 0, "unite": "", "nom": "Pommes de terre vapeur pour accompagner"}
            ],
            "etapes": [
                "**Préparer la viande :** Couper le bœuf en gros cubes et les éponger avec du papier absorbant pour qu'ils dorent bien.",
                "**Saisir :** Dans une cocotte, faire dorer les cubes de bœuf à l'huile par petites quantités, puis les réserver. Faire revenir les lardons dans la même cocotte.",
                "**Légumes :** Ajouter les oignons émincés, les carottes en rondelles et l'ail écrasé. Laisser colorer 5 min.",
                "**Fariner :** Remettre la viande, saupoudrer de farine et mélanger 2 min jusqu'à ce que tout soit bien enrobé.",
                "**Mouiller :** Verser le vin rouge et le bouillon, ajouter le bouquet garni, saler légèrement et poivrer. Porter à frémissement.",
                "**Mijoter :** Préchauffer le four à **160 °C**, couvrir la cocotte et enfourner **2 h 30**, jusqu'à ce que la viande se détache à la fourchette.",
                "**Champignons :** 20 min avant la fin, poêler les champignons coupés en quartiers et les ajouter à la cocotte.",
                "**Astuce de grand-mère :** Le bourguignon est encore meilleur réchauffé le lendemain, quand la sauce a bien pris la saveur de la viande."
            ]
        },
        {
            "id": 11,
            "categorie": "Entrées",
            "titre": "Œufs mimosa",
            "sous_titre": "L'entrée fraîche des repas de famille",
            "temps": "30 min",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 600,
            "image": None,
            "ingredients": [
                {"qte": 6, "unite": "", "nom": "œufs"},
                {"qte": 4, "unite": "c. à soupe", "nom": "de mayonnaise"},
                {"qte": 1, "unite": "c. à café", "nom": "de moutarde"},
                {"qte": 1, "unite": "c. à soupe", "nom": "de persil haché"},
                {"qte": 1, "unite": "c. à café", "nom": "de vinaigre"},
                {"qte": 6, "unite": "", "nom": "feuilles de salade verte"},
                {"qte": 1, "unite": "", "nom": "tomate (facultatif)"},
                {"qte": 0, "unite": "", "nom": "Sel, poivre et paprika"}
            ],
            "etapes": [
                "**Cuire les œufs :** Plonger les œufs dans l'eau bouillante et les laisser cuire **10 minutes**, puis les passer sous l'eau froide.",
                "**Écaler :** Écaler les œufs refroidis et les couper en deux dans la longueur.",
                "**Préparer la farce :** Retirer les jaunes, en garder un tiers pour la déco et écraser le reste à la fourchette.",
                "**Assaisonner :** Mélanger les jaunes écrasés avec la mayonnaise, la moutarde, le vinaigre, le sel et le poivre jusqu'à obtenir une crème lisse.",
                "**Garnir :** Remplir les moitiés de blancs avec la préparation, bien en dôme.",
                "**Finition mimosa :** Émietter le jaune réservé sur le dessus, ajouter le persil et une pointe de paprika.",
                "**Dresser :** Poser les œufs sur un lit de salade avec quelques quartiers de tomate et servir bien frais.",
                "**Astuce de grand-mère :** Piquez la coquille avant de cuire pour éviter qu'elle ne se fendille, et une mayonnaise maison la rend encore meilleure."
            ]
        },
        {
            "id": 12,
            "categorie": "Entrées",
            "titre": "Soupe à l'oignon gratinée",
            "sous_titre": "La soupe qui réchauffe les soirs d'hiver",
            "temps": "1 h",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 1500,
            "image": None,
            "ingredients": [
                {"qte": 1000, "unite": "g", "nom": "d'oignons jaunes"},
                {"qte": 50, "unite": "g", "nom": "de beurre"},
                {"qte": 1, "unite": "c. à soupe", "nom": "de farine"},
                {"qte": 15, "unite": "cl", "nom": "de vin blanc sec"},
                {"qte": 150, "unite": "cl", "nom": "de bouillon de bœuf ou de volaille"},
                {"qte": 1, "unite": "", "nom": "brin de thym"},
                {"qte": 12, "unite": "tranches", "nom": "de baguette"},
                {"qte": 150, "unite": "g", "nom": "de gruyère râpé"},
                {"qte": 0, "unite": "", "nom": "Sel et poivre"}
            ],
            "etapes": [
                "**Émincer :** Éplucher les oignons et les couper en fines lamelles.",
                "**Faire dorer :** Faire fondre le beurre dans une grande casserole et y faire revenir les oignons à feu moyen **20 minutes**, en remuant souvent, jusqu'à ce qu'ils soient bien dorés et fondants.",
                "**Fariner :** Saupoudrer de farine, mélanger 1 minute, puis verser le vin blanc et laisser réduire de moitié.",
                "**Mouiller :** Ajouter le bouillon chaud, le thym, du sel et du poivre, puis laisser mijoter **25 minutes** à feu doux.",
                "**Préparer les croûtons :** Préchauffer le four à **200 °C** (grill) et faire griller les tranches de baguette 3 minutes de chaque côté.",
                "**Gratiner :** Verser la soupe dans des bols allant au four, poser les croûtons dessus, couvrir de gruyère et passer 5 à 8 minutes sous le grill jusqu'à ce que le fromage soit doré et bien fondu.",
                "**Astuce de grand-mère :** Plus les oignons dorent lentement, plus la soupe est sucrée et parfumée : ne les brusquez pas."
            ]
        },
        {
            "id": 13,
            "categorie": "Cocktail - Boissons",
            "titre": "Sirop de thé glacé – Ice tea citron menthe",
            "sous_titre": "Sirop concentré à diluer, inspiré de la recette Cookomix (environ 75 cl)",
            "temps": "10 min + 17 min cuisson",
            "base_qte": 750,
            "base_unite": " ml",
            "minuteur_secondes": 720,
            "image": None,
            "ingredients": [
                {"qte": 600, "unite": "g", "nom": "de sucre en poudre"},
                {"qte": 500, "unite": "g", "nom": "de jus de citron (environ 1,5 kg de citrons)"},
                {"qte": 6, "unite": "sachets", "nom": "de thé noir"},
                {"qte": 20, "unite": "g", "nom": "de feuilles de menthe fraîche (feuilles seulement)"},
                {"qte": 0, "unite": "", "nom": "Eau très froide et glaçons pour servir"}
            ],
            "etapes": [
                "**Presser les citrons :** Presser les citrons pour obtenir 500 g de jus.",
                "**Cuire le sirop :** Dans une casserole, mélanger le sucre et le jus de citron. Chauffer à feu doux à moyen en remuant jusqu'à dissolution du sucre, puis laisser frémir **12 minutes** sans faire bouillir fort.",
                "**Infuser :** Ajouter les sachets de thé et les feuilles de menthe, puis laisser chauffer encore **5 minutes** à frémissement.",
                "**Filtrer :** Passer le sirop au tamis et le verser à l'aide d'un entonnoir dans une bouteille propre.",
                "**Refroidir :** Laisser refroidir à température ambiante, puis fermer et conserver au réfrigérateur (il se garde plusieurs mois).",
                "**Servir :** Diluer le sirop avec de l'eau très froide et ajouter des glaçons. À doser selon votre goût : le sirop est concentré, comptez par exemple 1 volume de sirop pour 6 volumes d'eau. Il se marie aussi avec de l'eau pétillante.",
                "**Astuce :** Pressez les citrons à l'avance : il en faut une grande quantité, environ 12 à 15 selon leur taille."
            ]
        },
        {
            "id": 14,
            "categorie": "Cocktail - Boissons",
            "titre": "Mojito",
            "sous_titre": "Le classique cubain, frais et citronné",
            "temps": "5 min",
            "base_qte": 4,
            "base_unite": "p",
            "minuteur_secondes": 0,
            "image": None,
            "ingredients": [
                {"qte": 24, "unite": "cl", "nom": "de rhum blanc"},
                {"qte": 4, "unite": "", "nom": "citrons verts"},
                {"qte": 8, "unite": "c. à café", "nom": "de sucre de canne en poudre"},
                {"qte": 40, "unite": "", "nom": "feuilles de menthe fraîche"},
                {"qte": 40, "unite": "cl", "nom": "d'eau gazeuse"},
                {"qte": 0, "unite": "", "nom": "Glaçons pilés"}
            ],
            "etapes": [
                "**Préparer les citrons :** Laver les citrons verts et les couper en petits morceaux (en 8 par citron). Répartir dans les verres.",
                "**Sucrer :** Ajouter le sucre dans chaque verre.",
                "**Écraser :** Ajouter la menthe et écraser doucement avec un pilon ou une cuillère pour libérer le jus du citron et les arômes, sans réduire la menthe en bouillie.",
                "**Glacer :** Remplir les verres de glaçons pilés.",
                "**Rhum :** Verser le rhum blanc sur la glace et remuer pour dissoudre le sucre.",
                "**Finition :** Compléter avec l'eau gazeuse, remuer délicatement et décorer d'un brin de menthe."
            ]
        },
        {
            "id": 15,
            "categorie": "Cocktail - Boissons",
            "titre": "Virgin mojito",
            "sous_titre": "Mojito sans alcool, pour toute la famille",
            "temps": "5 min",
            "base_qte": 4,
            "base_unite": "p",
            "minuteur_secondes": 0,
            "image": None,
            "ingredients": [
                {"qte": 4, "unite": "", "nom": "citrons verts"},
                {"qte": 8, "unite": "c. à café", "nom": "de sucre de canne en poudre"},
                {"qte": 40, "unite": "", "nom": "feuilles de menthe fraîche"},
                {"qte": 60, "unite": "cl", "nom": "d'eau gazeuse bien froide"},
                {"qte": 0, "unite": "", "nom": "Glaçons pilés"}
            ],
            "etapes": [
                "**Préparer les citrons :** Laver les citrons verts et les couper en petits morceaux (en 8 par citron). Répartir dans les verres.",
                "**Sucrer :** Ajouter le sucre dans chaque verre.",
                "**Écraser :** Ajouter la menthe et écraser doucement avec un pilon ou une cuillère pour libérer le jus du citron et les arômes, sans réduire la menthe en bouillie.",
                "**Glacer :** Remplir les verres de glaçons pilés.",
                "**Finition :** Compléter avec l'eau gazeuse, remuer délicatement pour dissoudre le sucre et décorer d'un brin de menthe.",
                "**Astuce :** Goûtez avant de servir : ajoutez un peu de sucre si c'est trop acide, ou le jus d'un demi-citron vert si c'est trop doux."
            ]
        },
        {
            "id": 16,
            "categorie": "Plats consistants",
            "titre": "Cabillaud en papillote",
            "sous_titre": "Poisson fondant, légumes croquants et citron",
            "temps": "15 min + 20 min cuisson",
            "base_qte": 4,
            "base_unite": "p",
            "minuteur_secondes": 1200,
            "image": None,
            "ingredients": [
                {"qte": 4, "unite": "", "nom": "filets de cabillaud (environ 150 g chacun)"},
                {"qte": 2, "unite": "", "nom": "courgettes"},
                {"qte": 2, "unite": "", "nom": "carottes"},
                {"qte": 2, "unite": "", "nom": "citrons"},
                {"qte": 4, "unite": "c. à soupe", "nom": "d'huile d'olive"},
                {"qte": 1, "unite": "c. à soupe", "nom": "d'aneth ou de persil haché"},
                {"qte": 0, "unite": "", "nom": "Sel et poivre"},
                {"qte": 0, "unite": "", "nom": "Riz ou pommes de terre vapeur pour accompagner"}
            ],
            "etapes": [
                "**Préchauffer :** Préchauffer le four à **180 °C**.",
                "**Préparer les légumes :** Éplucher les carottes et les couper en fines rondelles. Couper les courgettes en rondelles ou en petits bâtonnets. Couper un citron en fines tranches et presser l'autre.",
                "**Préparer les papillotes :** Découper 4 grandes feuilles de papier cuisson (ou d'aluminium). Répartir les légumes au centre de chaque feuille.",
                "**Poser le poisson :** Déposer un filet de cabillaud sur les légumes. Saler, poivrer, arroser d'un filet d'huile d'olive et de jus de citron, puis parsemer d'aneth. Poser 2 ou 3 tranches de citron dessus.",
                "**Fermer :** Replier le papier en refermant bien les bords pour que la papillote soit hermétique.",
                "**Cuisson :** Poser les papillotes sur une plaque et enfourner **20 minutes** : le poisson doit s'émietter facilement à la fourchette.",
                "**Servir :** Ouvrir les papillotes à table avec précaution (la vapeur est brûlante) et servir avec du riz ou des pommes de terre vapeur.",
                "**Astuce :** Pour des filets plus épais ou surgelés non décongelés, comptez 5 à 10 minutes de cuisson en plus."
            ]
        },
        {
            "id": 17,
            "categorie": "Plats consistants",
            "titre": "Pain de viande",
            "sous_titre": "À la façon de grand-mère, moelleux et parfumé",
            "temps": "20 min + 1 h cuisson",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 3600,
            "image": None,
            "ingredients": [
                {"qte": 800, "unite": "g", "nom": "de viande hachée (moitié bœuf, moitié porc)"},
                {"qte": 2, "unite": "", "nom": "oignons"},
                {"qte": 2, "unite": "gousses", "nom": "d'ail"},
                {"qte": 3, "unite": "tranches", "nom": "de pain de mie"},
                {"qte": 10, "unite": "cl", "nom": "de lait"},
                {"qte": 2, "unite": "", "nom": "œufs"},
                {"qte": 1, "unite": "c. à soupe", "nom": "de persil haché"},
                {"qte": 1, "unite": "c. à café", "nom": "de moutarde"},
                {"qte": 20, "unite": "g", "nom": "de beurre (pour le moule)"},
                {"qte": 0, "unite": "", "nom": "Sel, poivre et noix de muscade"},
                {"qte": 0, "unite": "", "nom": "Purée ou pommes de terre sautées pour accompagner"}
            ],
            "etapes": [
                "**Préchauffer :** Préchauffer le four à **180 °C** et beurrer un moule à cake.",
                "**Tremper le pain :** Émietter le pain de mie dans un bol, le couvrir de lait et laisser gonfler quelques minutes.",
                "**Préparer l'appareil :** Éplucher et hacher finement les oignons et l'ail. Les faire revenir 5 minutes dans un peu de beurre, puis laisser tiédir.",
                "**Mélanger :** Dans un grand saladier, mélanger la viande, le pain essoré, les oignons et l'ail, les œufs, le persil et la moutarde. Saler, poivrer et ajouter une pointe de muscade. Pétrir à la main jusqu'à obtenir une farce bien homogène.",
                "**Façonner :** Tasser la farce dans le moule en lissant le dessus.",
                "**Cuisson :** Enfourner **1 heure**. Couvrir d'une feuille d'aluminium pendant les 30 premières minutes pour garder le moelleux, puis la retirer pour dorer le dessus.",
                "**Repos :** Laisser reposer 10 minutes avant de démouler et de trancher.",
                "**Astuce de grand-mère :** Ne tassez pas trop la farce, pour garder un pain de viande moelleux. Il est aussi très bon froid, en tranches avec de la moutarde et des cornichons."
            ]
        },
        {
            "id": 18,
            "categorie": "Plats consistants",
            "titre": "Chicons au gratin",
            "sous_titre": "Chicons roulés dans le jambon, béchamel et fromage fondu",
            "temps": "20 min + 25 min cuisson",
            "base_qte": 4,
            "base_unite": "p",
            "minuteur_secondes": 1500,
            "image": None,
            "ingredients": [
                {"qte": 8, "unite": "", "nom": "chicons (endives) moyens"},
                {"qte": 8, "unite": "tranches", "nom": "de jambon blanc"},
                {"qte": 50, "unite": "g", "nom": "de beurre"},
                {"qte": 50, "unite": "g", "nom": "de farine"},
                {"qte": 60, "unite": "cl", "nom": "de lait"},
                {"qte": 120, "unite": "g", "nom": "de fromage râpé (gruyère ou emmental)"},
                {"qte": 1, "unite": "c. à café", "nom": "de jus de citron"},
                {"qte": 0, "unite": "", "nom": "Sel, poivre et noix de muscade"},
                {"qte": 0, "unite": "", "nom": "Purée ou pommes de terre vapeur pour accompagner"}
            ],
            "etapes": [
                "**Préparer les chicons :** Retirer les feuilles abîmées, couper la base et creuser un petit cône au pied de chaque chicon avec la pointe d'un couteau pour enlever l'amertume. Les rincer rapidement.",
                "**Cuire les chicons :** Les cuire **20 minutes** à la vapeur ou dans une casserole d'eau salée avec le jus de citron, jusqu'à ce qu'ils soient tendres. Les égoutter soigneusement et les presser doucement pour retirer l'eau.",
                "**Préchauffer :** Préchauffer le four à **200 °C** et beurrer un plat à gratin.",
                "**Préparer la béchamel :** Faire fondre le beurre dans une casserole, ajouter la farine et mélanger 1 minute. Verser le lait petit à petit en fouettant, puis laisser épaissir 5 à 8 minutes à feu doux. Saler, poivrer et ajouter une pointe de muscade. Incorporer la moitié du fromage râpé.",
                "**Rouler :** Enrouler chaque chicon dans une tranche de jambon et les poser côte à côte dans le plat.",
                "**Napper :** Recouvrir de béchamel et parsemer du reste du fromage râpé.",
                "**Gratiner :** Enfourner **25 minutes**, jusqu'à ce que le dessus soit bien doré et que la sauce bouillonne.",
                "**Astuce :** Bien égoutter les chicons est essentiel : s'ils retiennent l'eau, la sauce devient liquide. Pour une version sans jambon, posez-les directement dans le plat."
            ]
        },
        {
            "id": 19,
            "categorie": "Plats consistants",
            "titre": "Tomates farcies",
            "sous_titre": "Le grand classique des repas d'été, à servir avec du riz",
            "temps": "25 min + 45 min cuisson",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 2700,
            "image": None,
            "ingredients": [
                {"qte": 6, "unite": "", "nom": "grosses tomates rondes et fermes"},
                {"qte": 500, "unite": "g", "nom": "de viande hachée (bœuf, porc ou chair à saucisse)"},
                {"qte": 1, "unite": "", "nom": "oignon"},
                {"qte": 2, "unite": "gousses", "nom": "d'ail"},
                {"qte": 1, "unite": "", "nom": "œuf"},
                {"qte": 3, "unite": "c. à soupe", "nom": "de chapelure"},
                {"qte": 2, "unite": "c. à soupe", "nom": "de persil haché"},
                {"qte": 3, "unite": "c. à soupe", "nom": "d'huile d'olive"},
                {"qte": 0, "unite": "", "nom": "Sel et poivre"},
                {"qte": 0, "unite": "", "nom": "Riz blanc pour accompagner"}
            ],
            "etapes": [
                "**Préchauffer :** Préchauffer le four à **180 °C**.",
                "**Préparer les tomates :** Couper un chapeau au sommet de chaque tomate et le réserver. Évider les tomates avec une petite cuillère, garder la pulpe dans un bol, saler légèrement l'intérieur et les retourner quelques minutes sur du papier absorbant.",
                "**Préparer la farce :** Hacher finement l'oignon et l'ail. Dans un saladier, mélanger la viande, l'oignon, l'ail, l'œuf, la chapelure, le persil, du sel et du poivre, puis ajouter 2 cuillères de la pulpe de tomate écrasée.",
                "**Farcir :** Remplir les tomates de farce sans trop tasser et remettre les chapeaux.",
                "**Dresser le plat :** Poser les tomates dans un plat allant au four, côte à côte. Verser un peu de pulpe de tomate au fond du plat et arroser les tomates d'huile d'olive.",
                "**Cuisson :** Enfourner **45 minutes**, en arrosant avec le jus du plat à mi-cuisson. La viande doit être bien cuite à cœur.",
                "**Servir :** Servir bien chaud avec du riz, en arrosant du jus de cuisson.",
                "**Astuce :** Choisissez des tomates de taille régulière pour qu'elles cuisent en même temps, et pas trop mûres, pour qu'elles tiennent à la cuisson."
            ]
        },
        {
            "id": 20,
            "categorie": "Desserts",
            "titre": "Île flottante",
            "sous_titre": "Blancs en neige pochés sur crème anglaise et caramel",
            "temps": "40 min + refroidissement",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 0,
            "image": None,
            "ingredients": [
                {"qte": 6, "unite": "", "nom": "œufs (blancs et jaunes séparés)"},
                {"qte": 1, "unite": "l", "nom": "de lait entier"},
                {"qte": 1, "unite": "", "nom": "gousse de vanille"},
                {"qte": 80, "unite": "g", "nom": "de sucre (pour la crème anglaise)"},
                {"qte": 60, "unite": "g", "nom": "de sucre (pour les blancs)"},
                {"qte": 100, "unite": "g", "nom": "de sucre (pour le caramel)"},
                {"qte": 4, "unite": "c. à soupe", "nom": "d'eau (pour le caramel)"},
                {"qte": 1, "unite": "pincée", "nom": "de sel"}
            ],
            "etapes": [
                "**Séparer les œufs :** Séparer les blancs des jaunes avec soin : il ne doit pas rester de jaune dans les blancs.",
                "**Chauffer le lait :** Fendre la gousse de vanille en deux, gratter les graines et les mettre avec la gousse dans le lait. Porter doucement à frémissement, sans bouillir.",
                "**Monter les blancs :** Battre les blancs avec la pincée de sel jusqu'à ce qu'ils soient mousseux, puis ajouter les 60 g de sucre petit à petit en continuant de fouetter jusqu'à obtenir une neige ferme et brillante.",
                "**Pocher les îles :** À l'aide de deux grosses cuillères, former des quenelles de blancs et les déposer dans le lait frémissant, par fournées de 3 ou 4. Les laisser pocher environ **2 minutes de chaque côté**, puis les égoutter sur un torchon propre.",
                "**Préparer la crème anglaise :** Retirer la gousse de vanille et garder le lait chaud. Fouetter les jaunes avec les 80 g de sucre jusqu'à ce que le mélange blanchisse, puis verser le lait chaud petit à petit en fouettant.",
                "**Cuire la crème :** Remettre dans la casserole à feu doux et remuer sans cesse avec une spatule, **8 à 10 minutes**, jusqu'à ce que la crème nappe la cuillère. Ne surtout pas la laisser bouillir. La verser dans un plat creux et laisser refroidir, puis réfrigérer.",
                "**Faire le caramel :** Mettre le sucre et l'eau dans une petite casserole et chauffer à feu moyen, sans remuer, jusqu'à obtenir un caramel ambré. Le laisser tiédir quelques instants.",
                "**Dresser :** Poser les îles sur la crème anglaise bien froide et napper de caramel au dernier moment.",
                "**Astuce :** Si la crème commence à tourner, retirez-la aussitôt du feu et fouettez énergiquement, ou passez-la au mixeur plongeant."
            ]
        },
        {
            "id": 21,
            "categorie": "Petites gourmandises",
            "titre": "Truffes au chocolat",
            "sous_titre": "Ganache fondante roulée dans le cacao (environ 25 truffes)",
            "temps": "20 min + 2 h repos",
            "base_qte": 25,
            "base_unite": " truffes",
            "minuteur_secondes": 7200,
            "image": None,
            "ingredients": [
                {"qte": 200, "unite": "g", "nom": "de chocolat noir de qualité (60 à 70 % de cacao)"},
                {"qte": 20, "unite": "cl", "nom": "de crème liquide entière"},
                {"qte": 20, "unite": "g", "nom": "de beurre doux, en petits morceaux"},
                {"qte": 40, "unite": "g", "nom": "de cacao amer en poudre"}
            ],
            "etapes": [
                "**Hacher le chocolat :** Hacher finement le chocolat noir et le mettre dans un saladier.",
                "**Chauffer la crème :** Porter la crème à frémissement dans une casserole, sans la laisser bouillir.",
                "**Faire la ganache :** Verser la crème chaude sur le chocolat en 3 fois. Laisser reposer **1 minute**, puis mélanger doucement du centre vers l'extérieur jusqu'à obtenir une texture lisse et brillante. Ajouter le beurre et mélanger jusqu'à ce qu'il soit fondu.",
                "**Raffermir :** Filmer au contact et placer au réfrigérateur environ **2 heures**, jusqu'à ce que la ganache soit ferme.",
                "**Former les boules :** Prélever des portions d'environ 1 cuillère à café et les rouler rapidement entre les paumes (mains froides, sinon le chocolat fond).",
                "**Rouler dans le cacao :** Rouler chaque truffe dans le cacao étalé dans une assiette. Garder au frais jusqu'au moment de servir.",
                "**Astuce :** Elles se conservent **1 semaine** au réfrigérateur dans une boîte hermétique : les sortir 15 minutes avant de les déguster. Variantes : 1 c. à soupe de rhum, de Grand Marnier ou de café fort dans la ganache, ou enrobage de noisettes concassées, de noix de coco râpée ou de sucre glace."
            ]
        },
        {
            "id": 22,
            "categorie": "Entrées",
            "titre": "Potage velouté de cresson",
            "sous_titre": "Pour commencer le repas",
            "temps": "20 min + 30 min cuisson",
            "base_qte": 4,
            "base_unite": "p",
            "minuteur_secondes": 1800,
            "image": None,
            "ingredients": [
                {"qte": 300, "unite": "g", "nom": "de cresson blanchi à l'eau bouillante (6 min)"},
                {"qte": 1, "unite": "l", "nom": "de béchamel claire (voir la recette Béchamel claire)"},
                {"qte": 2, "unite": "", "nom": "jaunes d'œufs"},
                {"qte": 6, "unite": "c. à soupe", "nom": "de crème fraîche"},
                {"qte": 45, "unite": "g", "nom": "de beurre"},
                {"qte": 24, "unite": "", "nom": "petits croûtons frits"},
                {"qte": 0, "unite": "", "nom": "Sel, poivre et 1 pincée de sucre"}
            ],
            "etapes": [
                "**Préparer le cresson :** Égoutter le cresson, le rafraîchir sous l'eau courante, l'essorer entre les mains et le hacher grossièrement.",
                "**Faire étuver :** Le faire étuver avec **25 g de beurre** à feu modéré et ajouter une pincée de sucre.",
                "**Incorporer à la béchamel :** Après **10 minutes** de cuisson, incorporer le cresson à la béchamel. Brasser et faire cuire **10 minutes**.",
                "**Passer :** Passer la préparation au tamis fin ou la broyer au mixeur, puis remettre à feu doux pour chauffer sans bouillir.",
                "**Préparer la liaison :** Dans une terrine, délayer les jaunes d'œufs avec la crème.",
                "**Lier :** Au moment de servir, verser cette liaison dans le potage bien chaud en brassant avec une cuillère en bois.",
                "**Servir :** Retirer la casserole du feu, parsemer de noisettes de beurre (le reste des 45 g) et verser dans la soupière sur les croûtons grillés."
            ]
        },
        {
            "id": 23,
            "categorie": "Plats consistants",
            "sous_categorie": "Sauces",
            "titre": "Béchamel claire",
            "sous_titre": "La base légère des veloutés et des potages (environ 1 litre)",
            "temps": "5 min + 10 min cuisson",
            "base_qte": 1000,
            "base_unite": " ml",
            "minuteur_secondes": 600,
            "image": None,
            "ingredients": [
                {"qte": 40, "unite": "g", "nom": "de beurre"},
                {"qte": 40, "unite": "g", "nom": "de farine"},
                {"qte": 1000, "unite": "ml", "nom": "de lait"},
                {"qte": 0, "unite": "", "nom": "Sel, poivre et noix de muscade"}
            ],
            "etapes": [
                "**Chauffer le lait :** Faire tiédir le lait dans une casserole (il ne doit pas bouillir).",
                "**Faire le roux :** Dans une autre casserole, faire fondre le beurre à feu doux, ajouter la farine d'un coup et mélanger **1 minute** sans laisser colorer.",
                "**Ajouter le lait :** Verser le lait petit à petit en fouettant sans arrêt pour éviter les grumeaux.",
                "**Épaissir :** Laisser cuire à feu doux **10 minutes** en remuant, jusqu'à ce que la sauce nappe légèrement la cuillère : elle doit rester fluide.",
                "**Assaisonner :** Saler, poivrer et ajouter une pointe de muscade.",
                "**Astuce :** Si des grumeaux se forment, passez la sauce au chinois ou donnez un coup de mixeur plongeant."
            ]
        },
        {
            "id": 24,
            "categorie": "Entrées",
            "sous_categorie": "Potages",
            "titre": "Potage aux champignons",
            "sous_titre": "Potages divers",
            "temps": "20 min + 35 min cuisson",
            "base_qte": 4,
            "base_unite": "p",
            "minuteur_secondes": 2100,
            "image": None,
            "ingredients": [
                {"qte": 1250, "unite": "ml", "nom": "d'eau"},
                {"qte": 150, "unite": "g", "nom": "de champignons de Paris"},
                {"qte": 75, "unite": "g", "nom": "de crème de riz"},
                {"qte": 50, "unite": "g", "nom": "de beurre"},
                {"qte": 1, "unite": "", "nom": "oignon haché"},
                {"qte": 4, "unite": "c. à soupe", "nom": "de crème fraîche"},
                {"qte": 0, "unite": "", "nom": "Sel et poivre"}
            ],
            "etapes": [
                "**Préparer les champignons :** Laver les champignons sans les éplucher. En prendre **90 g** et les couper en fines lamelles (garder le reste pour la garniture).",
                "**Cuire :** Mettre les lamelles dans une casserole, recouvrir d'eau bouillante, ajouter l'oignon haché, saler et poivrer. Laisser cuire à feu doux **30 minutes**.",
                "**Mixer :** Passer au tamis ou broyer au mixeur, puis faire reprendre l'ébullition.",
                "**Épaissir :** Délayer la crème de riz avec 3 cuillerées d'eau froide et la verser dans le potage. Continuer l'ébullition pendant **2 minutes**.",
                "**Préparer la garniture :** Pendant ce temps, faire chauffer la moitié du beurre dans une petite sauteuse et y faire revenir le reste des champignons hachés, salés et poivrés.",
                "**Servir :** Hors du feu, incorporer les champignons au potage et verser dans une soupière chaude. Répartir le reste du beurre en noisettes à la surface.",
                "**Astuce :** La crème fraîche figure dans la liste des ingrédients du livre mais pas dans la préparation : on peut l'ajouter au moment de servir."
            ]
        },
        {
            "id": 25,
            "categorie": "Plats consistants",
            "titre": "Fondue au fromage",
            "sous_titre": "Pour 5 ou 6 personnes, avec un vin blanc d'Arbois",
            "temps": "10 min + 20 min cuisson",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 1200,
            "image": None,
            "ingredients": [
                {"qte": 450, "unite": "g", "nom": "de gruyère"},
                {"qte": 4, "unite": "verres", "nom": "de vin blanc sec"},
                {"qte": 2, "unite": "c. à soupe", "nom": "de kirsch"},
                {"qte": 1, "unite": "gousse", "nom": "d'ail"},
                {"qte": 1, "unite": "petite corbeille", "nom": "de pain coupé en petits cubes"},
                {"qte": 0, "unite": "", "nom": "Poivre"}
            ],
            "etapes": [
                "**Préparer le poêlon :** Frotter d'ail l'intérieur d'un poêlon en terre.",
                "**Garnir :** Mettre le fromage coupé en petites lamelles dans le poêlon et le recouvrir de vin blanc.",
                "**Faire fondre :** Placer le poêlon sur feu doux. Mélanger et tourner avec une cuillère en bois jusqu'à ce que le fromage soit transformé en une pâte lisse.",
                "**Assaisonner :** Arroser de kirsch, poivrer et laisser **1 minute** sur le feu.",
                "**Servir :** Placer le poêlon sur un réchaud au centre de la table. Chacun trempe dans la préparation un petit dé de pain piqué au bout d'une longue fourchette et l'enrobe complètement de fromage fondu.",
                "**Astuce :** Servir avec un vin blanc d'Arbois."
            ]
        },
        {
            "id": 26,
            "categorie": "Apéro",
            "titre": "Bouchées moelleuses carotte-chèvre",
            "sous_titre": "Pour 15 bouchées",
            "temps": "15 min + 15 min cuisson",
            "base_qte": 15,
            "base_unite": " bouchées",
            "minuteur_secondes": 900,
            "image": None,
            "ingredients": [
                {"qte": 2, "unite": "", "nom": "carottes fanes"},
                {"qte": 2, "unite": "c. à soupe", "nom": "de coriandre hachée"},
                {"qte": 150, "unite": "g", "nom": "de chèvre type Chavroux ou Petit Billy"},
                {"qte": 3, "unite": "", "nom": "œufs entiers"},
                {"qte": 125, "unite": "g", "nom": "de yaourt à la grecque"},
                {"qte": 70, "unite": "g", "nom": "de comté ou de gruyère râpé"},
                {"qte": 150, "unite": "g", "nom": "de farine avec poudre levante incorporée"},
                {"qte": 0, "unite": "½ c. à café", "nom": "de cumin en poudre"},
                {"qte": 0, "unite": "½ c. à café", "nom": "de graines de moutarde"},
                {"qte": 4, "unite": "c. à soupe", "nom": "d'huile d'olive"},
                {"qte": 0, "unite": "", "nom": "Sel et poivre du moulin"}
            ],
            "etapes": [
                "**Préchauffer :** Préchauffer le four à **180 °C** (th. 6).",
                "**Carottes :** Peler et râper les carottes.",
                "**Mélanger :** Dans un saladier, mélanger les œufs avec le cumin, les graines de moutarde, le yaourt et l'huile d'olive. Saler et poivrer.",
                "**Incorporer :** Ajouter la farine, puis le fromage râpé, les carottes et la coriandre.",
                "**Chèvre :** Ajouter le chèvre émietté et mélanger délicatement.",
                "**Cuisson :** Remplir des mini-moules à muffins en silicone et enfourner environ **15 minutes**.",
                "**Servir :** Servir à température ambiante, décoré d'un peu de coriandre."
            ]
        },
        {
            "id": 27,
            "categorie": "Plats consistants",
            "titre": "Quiche lorraine",
            "sous_titre": "Facile - à servir avec un vin blanc de la Moselle",
            "temps": "25 min + 30 min cuisson",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 1800,
            "image": None,
            "ingredients": [
                {"qte": 300, "unite": "g", "nom": "de pâte brisée (préparée 30 min à l'avance)"},
                {"qte": 4, "unite": "", "nom": "jaunes d'œufs"},
                {"qte": 8, "unite": "c. à soupe", "nom": "de crème fraîche"},
                {"qte": 1, "unite": "verre", "nom": "de lait cru"},
                {"qte": 200, "unite": "g", "nom": "de lard de poitrine fumé"},
                {"qte": 15, "unite": "g", "nom": "de beurre"},
                {"qte": 0, "unite": "", "nom": "Sel, poivre et muscade"}
            ],
            "etapes": [
                "**Lard :** Couper le lard en petits dés et le faire légèrement rissoler au beurre dans une petite poêle.",
                "**Appareil :** Dans une terrine, battre les jaunes d'œufs avec la crème et le lait. Saler, poivrer et ajouter 1 pincée de muscade.",
                "**Pâte :** Étendre la pâte au rouleau et en garnir un moule à tarte beurré et fariné.",
                "**Garnir :** Disposer les dés de lard sur le fond, puis verser le mélange de crème, lait et jaunes d'œufs.",
                "**Cuisson :** Enfourner dans le four préchauffé à **200 °C** pendant **30 à 35 minutes**, jusqu'à ce que la quiche soit dorée et l'appareil pris."
            ]
        },
        {
            "id": 28,
            "categorie": "Plats consistants",
            "titre": "Vol-au-vent financière",
            "sous_titre": "Niveau moyen - à servir avec un vin blanc sec d'Anjou",
            "temps": "30 min + 30 min cuisson",
            "base_qte": 6,
            "base_unite": "p",
            "minuteur_secondes": 600,
            "image": None,
            "ingredients": [
                {"qte": 1, "unite": "", "nom": "croûte de vol-au-vent en pâte feuilletée"},
                {"qte": 12, "unite": "", "nom": "petites quenelles de veau"},
                {"qte": 225, "unite": "g", "nom": "de champignons de Paris"},
                {"qte": 225, "unite": "g", "nom": "de crêtes et rognons de coq en conserve (1 petite boîte)"},
                {"qte": 18, "unite": "", "nom": "olives vertes"},
                {"qte": 0, "unite": "", "nom": "Le jus d'un demi-citron"},
                {"qte": 2, "unite": "", "nom": "petites truffes"},
                {"qte": 25, "unite": "g", "nom": "de beurre"},
                {"qte": 0, "unite": "", "nom": "Sel et poivre"},
                {"qte": 40, "unite": "g", "nom": "de beurre (pour la sauce)"},
                {"qte": 40, "unite": "g", "nom": "de farine (pour la sauce)"},
                {"qte": 50, "unite": "cl", "nom": "de bouillon de volaille (pour la sauce)"},
                {"qte": 5, "unite": "cl", "nom": "de madère (pour la sauce)"}
            ],
            "etapes": [
                "**Champignons :** Les laver, les couper en morceaux et les faire sauter dans **25 g de beurre** pendant **10 minutes**. Ajouter le jus de citron, saler et poivrer.",
                "**Quenelles :** Pendant ce temps, les pocher **10 minutes** dans l'eau bouillante salée.",
                "**Crêtes et rognons :** Ouvrir la boîte et égoutter les crêtes et les rognons de coq.",
                "**Sauce (ajout au livre) :** Faire fondre 40 g de beurre, ajouter la farine, mélanger **1 minute**, puis verser petit à petit le bouillon et le madère en fouettant jusqu'à épaississement.",
                "**Garniture :** Incorporer à la sauce les champignons et leur jus, les quenelles égouttées, les crêtes et les rognons en morceaux, les olives dénoyautées et les truffes en fines rondelles. Mélanger délicatement.",
                "**Croûte :** La réchauffer quelques minutes au four.",
                "**Servir :** Chauffer la préparation quelques minutes à feu doux, la verser dans la croûte et servir aussitôt."
            ]
        }
    ]

def charger_recettes():
    if os.path.exists(FICHIER_JSON):
        try:
            with open(FICHIER_JSON, "r", encoding="utf-8") as f:
                donnees = json.load(f)
                for r in donnees:
                    titre_actuel = r.get("titre", "")
                    for prefixe in ("🧇", "🍫", "🥧"):
                        if titre_actuel.startswith(prefixe):
                            r["titre"] = titre_actuel.replace(prefixe, "", 1).strip()
                            break
                if not any("brioche aux pépites de chocolat" in r.get("titre", "").lower() for r in donnees):
                    brioche_defaut = donnees_par_defaut()[3]
                    brioche_defaut["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                    donnees.append(brioche_defaut)
                if not any("pain d'épices" in r.get("titre", "").lower() for r in donnees):
                    pain_defaut = donnees_par_defaut()[4]
                    pain_defaut["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                    donnees.append(pain_defaut)
                if not any("sablé breton" in r.get("titre", "").lower() or "sable breton" in r.get("titre", "").lower() for r in donnees):
                    sable_defaut = next((item for item in donnees_par_defaut() if "sablé breton" in item.get("titre", "").lower()), None)
                    if sable_defaut:
                        sable_copie = dict(sable_defaut)
                        sable_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(sable_copie)
                if not any("gâteau au yaourt" in r.get("titre", "").lower() or "gateau au yaourt" in r.get("titre", "").lower() for r in donnees):
                    yaourt_defaut = next((item for item in donnees_par_defaut() if "gâteau au yaourt" in item.get("titre", "").lower()), None)
                    if yaourt_defaut:
                        yaourt_copie = dict(yaourt_defaut)
                        yaourt_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(yaourt_copie)
                if not any("blanquette" in r.get("titre", "").lower() for r in donnees):
                    blanquette_defaut = next((item for item in donnees_par_defaut() if "blanquette" in item.get("titre", "").lower()), None)
                    if blanquette_defaut:
                        blanquette_copie = dict(blanquette_defaut)
                        blanquette_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(blanquette_copie)
                if not any("bourguignon" in r.get("titre", "").lower() for r in donnees):
                    bourguignon_defaut = next((item for item in donnees_par_defaut() if "bourguignon" in item.get("titre", "").lower()), None)
                    if bourguignon_defaut:
                        bourguignon_copie = dict(bourguignon_defaut)
                        bourguignon_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(bourguignon_copie)
                if not any("mimosa" in r.get("titre", "").lower() for r in donnees):
                    mimosa_defaut = next((item for item in donnees_par_defaut() if "mimosa" in item.get("titre", "").lower()), None)
                    if mimosa_defaut:
                        mimosa_copie = dict(mimosa_defaut)
                        mimosa_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(mimosa_copie)
                if not any("soupe à l'oignon" in r.get("titre", "").lower() or "soupe a l'oignon" in r.get("titre", "").lower() for r in donnees):
                    soupe_defaut = next((item for item in donnees_par_defaut() if "soupe à l'oignon" in item.get("titre", "").lower()), None)
                    if soupe_defaut:
                        soupe_copie = dict(soupe_defaut)
                        soupe_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(soupe_copie)
                if not any("ice tea" in r.get("titre", "").lower() or "thé glacé" in r.get("titre", "").lower() for r in donnees):
                    icetea_defaut = next((item for item in donnees_par_defaut() if "ice tea" in item.get("titre", "").lower()), None)
                    if icetea_defaut:
                        icetea_copie = dict(icetea_defaut)
                        icetea_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(icetea_copie)
                if not any(r.get("titre", "").strip().lower() == "mojito" for r in donnees):
                    mojito_defaut = next((item for item in donnees_par_defaut() if item.get("titre", "").lower() == "mojito"), None)
                    if mojito_defaut:
                        mojito_copie = dict(mojito_defaut)
                        mojito_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(mojito_copie)
                if not any("virgin" in r.get("titre", "").lower() for r in donnees):
                    virgin_defaut = next((item for item in donnees_par_defaut() if item.get("titre", "").lower() == "virgin mojito"), None)
                    if virgin_defaut:
                        virgin_copie = dict(virgin_defaut)
                        virgin_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(virgin_copie)
                if not any("cabillaud" in r.get("titre", "").lower() for r in donnees):
                    cabillaud_defaut = next((item for item in donnees_par_defaut() if "cabillaud" in item.get("titre", "").lower()), None)
                    if cabillaud_defaut:
                        cabillaud_copie = dict(cabillaud_defaut)
                        cabillaud_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(cabillaud_copie)
                if not any("pain de viande" in r.get("titre", "").lower() for r in donnees):
                    pdv_defaut = next((item for item in donnees_par_defaut() if "pain de viande" in item.get("titre", "").lower()), None)
                    if pdv_defaut:
                        pdv_copie = dict(pdv_defaut)
                        pdv_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(pdv_copie)
                if not any("chicon" in r.get("titre", "").lower() or "endive" in r.get("titre", "").lower() for r in donnees):
                    chicon_defaut = next((item for item in donnees_par_defaut() if "chicon" in item.get("titre", "").lower()), None)
                    if chicon_defaut:
                        chicon_copie = dict(chicon_defaut)
                        chicon_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(chicon_copie)
                if not any("tomate" in r.get("titre", "").lower() and "farci" in r.get("titre", "").lower() for r in donnees):
                    tomates_defaut = next((item for item in donnees_par_defaut() if "tomates farcies" in item.get("titre", "").lower()), None)
                    if tomates_defaut:
                        tomates_copie = dict(tomates_defaut)
                        tomates_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(tomates_copie)
                if not any("île flottante" in r.get("titre", "").lower() or "ile flottante" in r.get("titre", "").lower() for r in donnees):
                    ile_defaut = next((item for item in donnees_par_defaut() if "île flottante" in item.get("titre", "").lower()), None)
                    if ile_defaut:
                        ile_copie = dict(ile_defaut)
                        ile_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(ile_copie)
                if not any("truffe" in r.get("titre", "").lower() for r in donnees):
                    truffes_defaut = next((item for item in donnees_par_defaut() if "truffes au chocolat" in item.get("titre", "").lower()), None)
                    if truffes_defaut:
                        truffes_copie = dict(truffes_defaut)
                        truffes_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(truffes_copie)
                if not any("cresson" in r.get("titre", "").lower() for r in donnees):
                    cresson_defaut = next((item for item in donnees_par_defaut() if "cresson" in item.get("titre", "").lower()), None)
                    if cresson_defaut:
                        cresson_copie = dict(cresson_defaut)
                        cresson_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(cresson_copie)
                if not any("béchamel" in r.get("titre", "").lower() or "bechamel" in r.get("titre", "").lower() for r in donnees):
                    bechamel_defaut = next((item for item in donnees_par_defaut() if "béchamel" in item.get("titre", "").lower()), None)
                    if bechamel_defaut:
                        bechamel_copie = dict(bechamel_defaut)
                        bechamel_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(bechamel_copie)
                if not any("potage aux champignons" in r.get("titre", "").lower() for r in donnees):
                    champi_defaut = next((item for item in donnees_par_defaut() if "potage aux champignons" in item.get("titre", "").lower()), None)
                    if champi_defaut:
                        champi_copie = dict(champi_defaut)
                        champi_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(champi_copie)
                if not any("fondue" in r.get("titre", "").lower() for r in donnees):
                    fondue_defaut = next((item for item in donnees_par_defaut() if "fondue" in item.get("titre", "").lower()), None)
                    if fondue_defaut:
                        fondue_copie = dict(fondue_defaut)
                        fondue_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(fondue_copie)
                if not any("carotte-chèvre" in r.get("titre", "").lower() for r in donnees):
                    bouchees_defaut = next((item for item in donnees_par_defaut() if "carotte-chèvre" in item.get("titre", "").lower()), None)
                    if bouchees_defaut:
                        bouchees_copie = dict(bouchees_defaut)
                        bouchees_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(bouchees_copie)
                if not any("quiche lorraine" in r.get("titre", "").lower() for r in donnees):
                    quiche_defaut = next((item for item in donnees_par_defaut() if "quiche lorraine" in item.get("titre", "").lower()), None)
                    if quiche_defaut:
                        quiche_copie = dict(quiche_defaut)
                        quiche_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(quiche_copie)
                if not any("vol-au-vent" in r.get("titre", "").lower() for r in donnees):
                    vol_defaut = next((item for item in donnees_par_defaut() if "vol-au-vent" in item.get("titre", "").lower()), None)
                    if vol_defaut:
                        vol_copie = dict(vol_defaut)
                        vol_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(vol_copie)
                appliquer_sous_categories_auto(donnees)
                return donnees
        except Exception:
            pass
    donnees = appliquer_sous_categories_auto(donnees_par_defaut())
    sauvegarder_recettes(donnees)
    return donnees

def sauvegarder_recettes(recettes):
    st.session_state.recettes = recettes
    try:
        with open(FICHIER_JSON, "w", encoding="utf-8") as f:
            json.dump(recettes, f, ensure_ascii=False, indent=4)
    except Exception:
        pass

def parser_ingredients(texte):
    liste = []
    for ligne in texte.splitlines():
        if ligne.strip():
            parties = [p.strip() for p in ligne.split("|")]
            if len(parties) == 3:
                try:
                    qte = float(parties[0].replace(",", "."))
                except ValueError:
                    qte = 0
                liste.append({"qte": qte, "unite": parties[1], "nom": parties[2]})
            else:
                liste.append({"qte": 0, "unite": "", "nom": ligne.strip()})
    return liste

def formater_ingredients_pour_edition(ingredients):
    lignes = []
    for ing in ingredients:
        qte = int(ing["qte"]) if float(ing["qte"]).is_integer() else ing["qte"]
        lignes.append(f"{qte} | {ing['unite']} | {ing['nom']}")
    return "\n".join(lignes)

def filtrer_recettes(recettes, terme="", filtre_temps="Tous"):
    terme = terme.lower().strip()
    resultats = []
    for r in recettes:
        if terme:
            dans_titre = terme in r["titre"].lower()
            dans_sous_titre = terme in r.get("sous_titre", "").lower()
            dans_ingredients = any(terme in ing["nom"].lower() for ing in r["ingredients"])
            if not (dans_titre or dans_sous_titre or dans_ingredients):
                continue

        if filtre_temps != "Tous":
            mins = extraire_minutes(r.get("temps", ""))
            if filtre_temps == "⚡ Rapide (≤ 30 min)":
                if mins is None or mins > 30:
                    continue
            elif filtre_temps == "⏱️ Moyen (30 - 60 min)":
                if mins is None or mins <= 30 or mins > 60:
                    continue
            elif filtre_temps == "🍲 Long / Repos (> 1h)":
                if mins is None or mins <= 60:
                    continue

        resultats.append(r)
    return resultats

if "recettes" not in st.session_state:
    st.session_state.recettes = charger_recettes()
if "vue" not in st.session_state:
    st.session_state.vue = "accueil"
if "categorie_choisie" not in st.session_state:
    st.session_state.categorie_choisie = None
if "recette_id_choisie" not in st.session_state:
    st.session_state.recette_id_choisie = None
if "modifs_en_attente" not in st.session_state:
    st.session_state.modifs_en_attente = False
if "liste_courses" not in st.session_state:
    st.session_state.liste_courses = []

RECETTES = st.session_state.recettes

def changer_vue(vue, cat=None, recette_id=None):
    st.session_state.vue = vue
    if cat is not None:
        st.session_state.categorie_choisie = cat
    if recette_id is not None:
        st.session_state.recette_id_choisie = recette_id

def get_recette_par_id(rid):
    for r in RECETTES:
        if r["id"] == rid:
            return r
    return None


def logo_vers_data_uri(chemin):
    try:
        with open(chemin, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        ext = "png" if chemin.lower().endswith(".png") else "jpeg"
        return f"data:image/{ext};base64,{b64}"
    except Exception:
        return None

def afficher_carte_categorie(cat, icone):
    """Carte de catégorie : zone d'icône de hauteur fixe pour un alignement parfait."""
    nb = len([r for r in RECETTES if r["categorie"] == cat])
    logo_path = trouver_logo_categorie(cat)
    logo_uri = logo_vers_data_uri(logo_path) if logo_path else None
    if logo_uri:
        icone_html = f"<div class='cat-icone'><img src='{logo_uri}' alt=''></div>"
    else:
        icone_html = f"<div class='cat-icone'><div class='cat-emoji'>{icone}</div></div>"
    with st.container(border=True):
        st.markdown(
            icone_html
            + f"<div class='cat-nom'>{html.escape(cat)}</div>"
            + f"<div class='cat-nb'>{nb} recette{'s' if nb > 1 else ''}</div>",
            unsafe_allow_html=True
        )
        st.button(
            "Ouvrir →",
            key=cat,
            on_click=changer_vue,
            args=("categorie", cat),
            use_container_width=True
        )

def etape_vers_html(texte):
    """Convertit le **gras** et *italique* d'une étape en HTML (texte échappé)."""
    s = html.escape(texte)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
    return s

def afficher_carte_recette(r, prefixe_cle, avec_categorie=True):
    """Carte de recette (miniature, titre, pastilles, bouton Voir)."""
    icone_cat = CATEGORIES_CONFIG.get(r["categorie"], "🍽️")
    img_rec = obtenir_image_recette(r)

    chips = ""
    if avec_categorie:
        chips += f"<span class='chip'>{icone_cat} {html.escape(r['categorie'])}</span>"
    chips += f"<span class='chip'>⏱️ {html.escape(str(r.get('temps', '')))}</span>"

    sous_titre = ""
    if r.get("sous_titre"):
        sous_titre = f"<div class='carte-sous-titre'>{html.escape(r['sous_titre'])}</div>"

    with st.container(border=True):
        if img_rec:
            col_img, col_txt, col_btn = st.columns([0.9, 2.6, 1])
            with col_img:
                st.image(img_rec, width=100)
        else:
            col_txt, col_btn = st.columns([3.5, 1])
        with col_txt:
            st.markdown(
                f"<div class='carte-titre'>{html.escape(r['titre'])}</div>{sous_titre}{chips}",
                unsafe_allow_html=True
            )
        with col_btn:
            st.write("")
            st.button(
                "Voir →",
                key=f"{prefixe_cle}_{r['id']}",
                on_click=changer_vue,
                args=("recette", None, r["id"]),
                use_container_width=True,
                type="primary"
            )

# --- BARRE LATÉRALE : LISTE DE COURSES & ACCÈS ADMIN ---
with st.sidebar:
    st.markdown("<div class='section-titre' style='margin-top:0'>📖 Mon Carnet</div>", unsafe_allow_html=True)
    st.write("")
    nb_courses = len(st.session_state.liste_courses)
    st.button(
        f"🛒 Liste de courses ({nb_courses})",
        on_click=changer_vue,
        args=("courses",),
        use_container_width=True,
        type="primary" if nb_courses > 0 else "secondary"
    )

    st.divider()
    label_admin = "🔓 Administration (Connecté)" if st.session_state.admin_authentifie else "🔒 Administration"
    st.button(
        label_admin,
        on_click=changer_vue,
        args=("admin",),
        use_container_width=True
    )

# --- VUE 1 : PAGE D'ACCUEIL + BANNIÈRE + RECHERCHE + FILTRE TEMPS ---
if st.session_state.vue == "accueil":
    nb_total = len(RECETTES)
    nb_cats = len([c for c in CATEGORIES if any(r["categorie"] == c for r in RECETTES)])
    st.markdown(
        "<div class='hero'>"
        "<div class='kicker'>Cuisine de famille</div>"
        "<h1>Mon Carnet de Recettes</h1>"
        "<p>Toutes mes recettes de famille, gourmandises et petits plats mijotés.</p>"
        "<div class='ornement'>✦ ✦ ✦</div>"
        f"<div class='stats'><span class='chip'>📖 {nb_total} recettes</span>"
        f"<span class='chip'>🗂️ {nb_cats} catégories</span></div>"
        "</div>",
        unsafe_allow_html=True
    )

    if st.session_state.admin_authentifie:
        col_search, col_temps, col_btn = st.columns([2.4, 1.5, 1])
        with col_search:
            recherche = st.text_input(
                "Rechercher",
                placeholder="🔍 Plat ou ingrédient...",
                label_visibility="collapsed"
            )
        with col_temps:
            filtre_temps = st.selectbox(
                "Temps",
                ["Tous", "⚡ Rapide (≤ 30 min)", "⏱️ Moyen (30 - 60 min)", "🍲 Long / Repos (> 1h)"],
                label_visibility="collapsed"
            )
        with col_btn:
            st.button("➕ Ajouter", on_click=changer_vue, args=("ajouter",), use_container_width=True, type="primary")
    else:
        col_search, col_temps = st.columns([2.6, 1.5])
        with col_search:
            recherche = st.text_input(
                "Rechercher",
                placeholder="🔍 Plat ou ingrédient...",
                label_visibility="collapsed"
            )
        with col_temps:
            filtre_temps = st.selectbox(
                "Temps",
                ["Tous", "⚡ Rapide (≤ 30 min)", "⏱️ Moyen (30 - 60 min)", "🍲 Long / Repos (> 1h)"],
                label_visibility="collapsed"
            )

    st.write("")

    if recherche.strip() or filtre_temps != "Tous":
        resultats = filtrer_recettes(RECETTES, recherche, filtre_temps)
        st.markdown(f"<div class='section-titre'>Résultats ({len(resultats)})</div>", unsafe_allow_html=True)
        st.write("")
        if not resultats:
            st.info("Aucune recette ne correspond à vos critères.")
        else:
            for r in resultats:
                afficher_carte_recette(r, "search")
    else:
        st.markdown("<div class='section-titre'>🍽️ Explorer par catégorie</div>", unsafe_allow_html=True)
        st.write("")
        items = list(CATEGORIES_CONFIG.items())
        for debut in range(0, len(items), 2):
            ligne = items[debut:debut + 2]
            if len(ligne) == 2:
                cols = st.columns(2)
            else:
                # carte seule : centrée, même largeur qu'une carte de la grille
                cols = st.columns([1, 2, 1])[1:2]
            for col, (cat, icone) in zip(cols, ligne):
                with col:
                    afficher_carte_categorie(cat, icone)

        recentes = sorted(RECETTES, key=lambda r: r.get("id", 0), reverse=True)[:3]
        if recentes:
            st.markdown("<div class='section-titre'>✨ Dernières recettes</div>", unsafe_allow_html=True)
            st.write("")
            for r in recentes:
                afficher_carte_recette(r, "new")


# --- VUE 2 : FORMULAIRE D'AJOUT (RÉSERVÉ ADMIN) ---
elif st.session_state.vue == "ajouter":
    if not st.session_state.admin_authentifie:
        st.warning("🔒 Accès réservé à l'administrateur. Veuillez vous connecter pour ajouter une recette.")
        st.session_state.admin_redirect_vue = "ajouter"
        st.session_state.admin_redirect_recette_id = None
        c_log1, c_log2 = st.columns(2)
        c_log1.button("🔓 Se connecter en admin", on_click=changer_vue, args=("admin",), type="primary", use_container_width=True)
        c_log2.button("⬅️ Retour à l'accueil", on_click=changer_vue, args=("accueil",), use_container_width=True)
    else:
        st.button("⬅️ Annuler et retour", on_click=changer_vue, args=("accueil",))
        st.title("➕ Nouvelle recette")

        with st.form("form_ajout"):
            titre = st.text_input("Nom du plat *")
            sous_titre = st.text_input("Sous-titre ou origine (optionnel)")
            
            col1, col2, col3 = st.columns(3)
            categorie = col1.selectbox("Catégorie *", CATEGORIES)
            temps = col2.text_input("Temps global", placeholder="Ex: 30 min")
            minuteur = col3.number_input("Minuteur cuisson (sec)", min_value=0, step=10, value=0)

            col_b1, col_b2 = st.columns(2)
            base_qte = col_b1.number_input("Base de la recette (ex: 4 ou 500)", min_value=1, step=1, value=4)
            base_unite = col_b2.text_input("Unité de base (ex: p, gr, kg, pièces)", value="p")

            sous_cat = st.selectbox(
                "Sous-catégorie (optionnel)",
                OPTIONS_SOUS_CAT,
                help="S'applique seulement si la catégorie choisie contient cette sous-catégorie (ex : Sauces dans Plats consistants)."
            )

            photo = st.file_uploader("Photo du plat (optionnel)", type=["jpg", "jpeg", "png"])

            st.caption("Format ingrédients : `Quantité | Unité | Nom` (ex: `250 | g | de farine` ou `0 | | Sel et poivre`)")
            ingredients_txt = st.text_area("Ingrédients (un par ligne) *", placeholder="200 | g | de chocolat\n4 | œufs | \n1 | pincée | de sel")
            etapes_txt = st.text_area("Étapes de préparation (une par ligne) *", placeholder="Faire fondre le chocolat.\nAjouter les œufs.")

            soumis = st.form_submit_button("💾 Enregistrer la recette", use_container_width=True, type="primary")

            if soumis:
                if not titre or not ingredients_txt or not etapes_txt:
                    st.error("Merci de remplir au moins le titre, les ingrédients et les étapes.")
                else:
                    nouvel_id = max([r["id"] for r in RECETTES], default=0) + 1
                    nouvelle_recette = {
                        "id": nouvel_id,
                        "categorie": categorie,
                        "titre": titre,
                        "sous_titre": sous_titre,
                        "temps": temps if temps else "Non précisé",
                        "base_qte": int(base_qte),
                        "base_unite": base_unite.strip() if base_unite.strip() else "p",
                        "minuteur_secondes": int(minuteur),
                        "sous_categorie": valider_sous_categorie(categorie, sous_cat),
                        "image": image_vers_base64(photo),
                        "ingredients": parser_ingredients(ingredients_txt),
                        "etapes": [ligne.strip() for ligne in etapes_txt.splitlines() if ligne.strip()]
                    }
                    RECETTES.append(nouvelle_recette)
                    sauvegarder_recettes(RECETTES)
                    st.session_state.modifs_en_attente = True
                    changer_vue("recette", categorie, nouvel_id)
                    st.rerun()

# --- VUE 3 : FORMULAIRE DE MODIFICATION (RÉSERVÉ ADMIN) ---
elif st.session_state.vue == "modifier":
    recette = get_recette_par_id(st.session_state.recette_id_choisie)
    if not recette:
        changer_vue("accueil")
        st.rerun()

    if not st.session_state.admin_authentifie:
        st.warning("🔒 Accès réservé à l'administrateur. Veuillez vous connecter pour modifier une recette.")
        st.session_state.admin_redirect_vue = "modifier"
        st.session_state.admin_redirect_recette_id = recette["id"]
        c_log1, c_log2 = st.columns(2)
        c_log1.button("🔓 Se connecter en admin", on_click=changer_vue, args=("admin",), type="primary", use_container_width=True)
        c_log2.button("⬅️ Retour à la recette", on_click=changer_vue, args=("recette", recette["categorie"], recette["id"]), use_container_width=True)
    else:
        st.button("⬅️ Annuler", on_click=changer_vue, args=("recette", recette["categorie"], recette["id"]))
        st.title(f"✏️ Modifier : {recette['titre']}")
        img_actuelle = obtenir_image_recette(recette)

        with st.form("form_modif"):
            titre = st.text_input("Nom du plat *", value=recette["titre"])
            sous_titre = st.text_input("Sous-titre ou origine", value=recette.get("sous_titre", ""))
            
            col1, col2, col3 = st.columns(3)
            index_cat = CATEGORIES.index(recette["categorie"]) if recette["categorie"] in CATEGORIES else 0
            categorie = col1.selectbox("Catégorie *", CATEGORIES, index=index_cat)
            temps = col2.text_input("Temps global", value=recette.get("temps", ""))
            minuteur = col3.number_input("Minuteur cuisson (sec)", min_value=0, step=10, value=int(recette.get("minuteur_secondes", 0)))

            col_b1, col_b2 = st.columns(2)
            base_qte = col_b1.number_input("Base de la recette (ex: 4 ou 500)", min_value=1, step=1, value=int(recette.get("base_qte", 1)))
            base_unite = col_b2.text_input("Unité de base (ex: p, gr, kg, pièces)", value=recette.get("base_unite", "p"))

            sc_actuelle = recette.get("sous_categorie", "")
            sous_cat = st.selectbox(
                "Sous-catégorie (optionnel)",
                OPTIONS_SOUS_CAT,
                index=OPTIONS_SOUS_CAT.index(sc_actuelle) if sc_actuelle in OPTIONS_SOUS_CAT else 0,
                help="S'applique seulement si la catégorie choisie contient cette sous-catégorie (ex : Sauces dans Plats consistants)."
            )

            photo = st.file_uploader("Remplacer la photo (laisser vide pour conserver l'actuelle)", type=["jpg", "jpeg", "png"])
            supprimer_photo = st.checkbox("Supprimer la photo actuelle") if img_actuelle else False

            st.caption("Format ingrédients : `Quantité | Unité | Nom`")
            ingredients_txt = st.text_area(
                "Ingrédients (un par ligne) *",
                value=formater_ingredients_pour_edition(recette["ingredients"]),
                height=180
            )
            etapes_txt = st.text_area(
                "Étapes de préparation (une par ligne) *",
                value="\n".join(recette["etapes"]),
                height=180
            )

            soumis = st.form_submit_button("💾 Enregistrer les modifications", use_container_width=True, type="primary")

            if soumis:
                if not titre or not ingredients_txt or not etapes_txt:
                    st.error("Merci de remplir au moins le titre, les ingrédients et les étapes.")
                else:
                    nouvelle_image = recette.get("image")
                    if supprimer_photo:
                        nouvelle_image = None
                    elif photo is not None:
                        nouvelle_image = image_vers_base64(photo)

                    recette["titre"] = titre
                    recette["sous_titre"] = sous_titre
                    recette["categorie"] = categorie
                    recette["temps"] = temps if temps else "Non précisé"
                    recette["base_qte"] = int(base_qte)
                    recette["base_unite"] = base_unite.strip() if base_unite.strip() else "p"
                    recette["minuteur_secondes"] = int(minuteur)
                    recette["sous_categorie"] = valider_sous_categorie(categorie, sous_cat)
                    recette["image"] = nouvelle_image
                    recette["ingredients"] = parser_ingredients(ingredients_txt)
                    recette["etapes"] = [ligne.strip() for ligne in etapes_txt.splitlines() if ligne.strip()]

                    sauvegarder_recettes(RECETTES)
                    st.session_state.modifs_en_attente = True
                    changer_vue("recette", categorie, recette["id"])
                    st.rerun()

# --- VUE 4 : LISTE DES RECETTES DE LA CATÉGORIE ---
elif st.session_state.vue == "categorie":
    cat_actuelle = st.session_state.categorie_choisie
    icone_cat = CATEGORIES_CONFIG.get(cat_actuelle, "🍽️")
    logo_path = trouver_logo_categorie(cat_actuelle)
    
    st.button("⬅️ Retour à l'accueil", on_click=changer_vue, args=("accueil",))
    if logo_path:
        col_logo_cat, col_titre_cat = st.columns([0.8, 4])
        with col_logo_cat:
            st.image(logo_path, width=85)
        with col_titre_cat:
            st.title(cat_actuelle)
    else:
        st.title(f"{icone_cat} {cat_actuelle}")

    recettes_filtrees = [r for r in RECETTES if r["categorie"] == cat_actuelle]
    st.caption(f"{len(recettes_filtrees)} recette{'s' if len(recettes_filtrees) > 1 else ''}")

    if not recettes_filtrees:
        st.info("Aucune recette dans cette catégorie.")
    else:
        sous_cats = SOUS_CATEGORIES.get(cat_actuelle, {})
        principales = [r for r in recettes_filtrees if r.get("sous_categorie") not in sous_cats]
        groupes = [
            (nom_sc, icone_sc, [r for r in recettes_filtrees if r.get("sous_categorie") == nom_sc])
            for nom_sc, icone_sc in sous_cats.items()
        ]
        groupes = [g for g in groupes if g[2]]

        # Raccourcis : un bouton par sous-catégorie pour aller directement à la bonne section
        cle_filtre = f"filtre_sc_{cat_actuelle}"
        options_filtre = [("Tout", f"Tout ({len(recettes_filtrees)})")]
        if groupes:
            if principales:
                options_filtre.append(("Plats", f"{icone_cat} Plats ({len(principales)})"))
            for nom_sc, icone_sc, liste_sc in groupes:
                options_filtre.append((nom_sc, f"{icone_sc} {nom_sc} ({len(liste_sc)})"))
        if st.session_state.get(cle_filtre) not in [o[0] for o in options_filtre]:
            st.session_state[cle_filtre] = "Tout"
        actif = st.session_state[cle_filtre]

        if groupes:
            cols_filtre = st.columns(len(options_filtre))
            for col_f, (val, lbl) in zip(cols_filtre, options_filtre):
                if col_f.button(
                    lbl,
                    key=f"btn_{cle_filtre}_{val}",
                    use_container_width=True,
                    type="primary" if val == actif else "secondary"
                ):
                    st.session_state[cle_filtre] = val
                    st.rerun()
            st.write("")

        if actif in ("Tout", "Plats"):
            if principales and groupes:
                st.markdown(f"<div class='section-titre'>{icone_cat} Plats ({len(principales)})</div>", unsafe_allow_html=True)
                st.write("")
            for r in principales:
                afficher_carte_recette(r, "rec", avec_categorie=False)

        for nom_sc, icone_sc, liste_sc in groupes:
            if actif not in ("Tout", nom_sc):
                continue
            st.markdown(f"<div class='section-titre'>{icone_sc} {html.escape(nom_sc)} ({len(liste_sc)})</div>", unsafe_allow_html=True)
            st.write("")
            for r in liste_sc:
                afficher_carte_recette(r, "rec", avec_categorie=False)

# --- VUE 5 : DÉTAIL D'UNE RECETTE + GRADUATIONS CLIQUABLES + EXPORT PDF ---
elif st.session_state.vue == "recette":
    recette = get_recette_par_id(st.session_state.recette_id_choisie)
    if not recette:
        changer_vue("accueil")
        st.rerun()

    if st.session_state.admin_authentifie:
        col_nav1, col_nav2, col_edit, col_del = st.columns([2.2, 1.4, 1.5, 1.5])
        col_nav1.button(f"⬅️ {recette['categorie']}", on_click=changer_vue, args=("categorie", recette["categorie"]), use_container_width=True)
        col_nav2.button("🏠 Accueil", on_click=changer_vue, args=("accueil",), use_container_width=True)
        col_edit.button("✏️ Modifier", on_click=changer_vue, args=("modifier", None, recette["id"]), use_container_width=True)
        with col_del:
            if st.button("🗑️ Supprimer", use_container_width=True):
                st.session_state.confirm_delete = True

        if st.session_state.get("confirm_delete"):
            st.warning(f"Voulez-vous vraiment supprimer **{recette['titre']}** ?")
            c1, c2 = st.columns(2)
            if c1.button("✅ Oui, supprimer", type="primary", use_container_width=True):
                cat_retour = recette["categorie"]
                RECETTES[:] = [r for r in RECETTES if r["id"] != recette["id"]]
                sauvegarder_recettes(RECETTES)
                st.session_state.modifs_en_attente = True
                st.session_state.confirm_delete = False
                changer_vue("categorie", cat_retour)
                st.rerun()
            if c2.button("❌ Annuler", use_container_width=True):
                st.session_state.confirm_delete = False
                st.rerun()
    else:
        col_nav1, col_nav2 = st.columns(2)
        col_nav1.button(f"⬅️ {recette['categorie']}", on_click=changer_vue, args=("categorie", recette["categorie"]), use_container_width=True)
        col_nav2.button("🏠 Accueil", on_click=changer_vue, args=("accueil",), use_container_width=True)

    icone_cat = CATEGORIES_CONFIG.get(recette["categorie"], "🍽️")
    chips_recette = (
        f"<span class='chip chip-primary'>{icone_cat} {html.escape(recette['categorie'])}</span>"
        f"<span class='chip'>⏱️ {html.escape(str(recette['temps']))}</span>"
    )
    sous_titre_recette = ""
    if recette.get("sous_titre"):
        sous_titre_recette = f"<div class='recette-sous-titre'>{html.escape(recette['sous_titre'])}</div>"

    img_rec = obtenir_image_recette(recette)
    if img_rec:
        col_titre, col_vignette = st.columns([3, 1.2])
        with col_titre:
            st.title(recette["titre"])
            st.markdown(sous_titre_recette + chips_recette, unsafe_allow_html=True)
        with col_vignette:
            st.image(img_rec, width=170)
    else:
        st.title(recette["titre"])
        st.markdown(sous_titre_recette + chips_recette, unsafe_allow_html=True)

    st.write("")

    base_qte = int(recette.get("base_qte", 1))
    base_unite = recette.get("base_unite", "p")

    facteurs = [0.25, 0.5, 1, 2, 3, 4, 5]
    grad_data = []
    for f in facteurs:
        qte_calc = max(1, round(f * base_qte))
        label_f = "÷4" if f == 0.25 else ("÷2" if f == 0.5 else f"x{f}")
        opt_str = f"{label_f} ({qte_calc}{base_unite})"
        grad_data.append({"f_val": f, "opt": opt_str, "f_lbl": label_f, "q_lbl": f"{qte_calc}{base_unite}"})

    idx_key = f"grad_idx_{recette['id']}"
    if idx_key not in st.session_state:
        st.session_state[idx_key] = 2

    idx_actif = st.session_state[idx_key]

    with st.container(border=True):
        st.markdown("<div class='section-titre' style='margin-top:0'>⚖️ Ajuster les quantités</div>", unsafe_allow_html=True)
        st.caption(f"Cliquez sur une graduation pour adapter les proportions (base : {base_qte}{base_unite})")
        cols_grad = st.columns(len(grad_data))
        for i, item in enumerate(grad_data):
            with cols_grad[i]:
                st.markdown('<div class="grad-btn-wrap">', unsafe_allow_html=True)
                est_actif = (i == idx_actif)
                if st.button(
                    f"{item['f_lbl']}\n{item['q_lbl']}",
                    key=f"btn_grad_{recette['id']}_{i}",
                    type="primary" if est_actif else "secondary",
                    use_container_width=True
                ):
                    st.session_state[idx_key] = i
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)
        st.progress((idx_actif + 1) / len(grad_data))

    choix_multi = grad_data[idx_actif]["opt"]
    ratio = grad_data[idx_actif]["f_val"]

    st.write("")
    nb_courses_rec = len(st.session_state.liste_courses)
    col_act1, col_act2, col_act3 = st.columns(3)
    with col_act1:
        if st.button("➕ Ajouter la sélection", use_container_width=True, type="primary"):
            # Uniquement les ingrédients cochés
            ings_selectionnes = [
                ing for idx, ing in enumerate(recette["ingredients"])
                if st.session_state.get(f"chk_{recette['id']}_{idx}", False)
            ]
            if not ings_selectionnes:
                st.toast("Cochez d'abord les ingrédients à ajouter à la liste.", icon="☑️")
            else:
                st.session_state.liste_courses.append({
                    "recette": recette["titre"],
                    "portion": choix_multi,
                    "ingredients": [
                        {
                            "qte": max(1, round(ing["qte"] * ratio)) if ing["qte"] > 0 else 0,
                            "unite": ing["unite"],
                            "nom": ing["nom"]
                        }
                        for ing in ings_selectionnes
                    ]
                })
                st.toast(
                    f"{len(ings_selectionnes)} ingrédient(s) de '{recette['titre']}' ajouté(s) à la liste de courses !",
                    icon="🛒"
                )
                st.rerun()

    with col_act2:
        st.button(
            f"🛒 Liste de courses ({nb_courses_rec})",
            key=f"voir_courses_{recette['id']}",
            on_click=changer_vue,
            args=("courses",),
            use_container_width=True
        )

    with col_act3:
        nom_fichier_propre = re.sub(r"[^a-zA-Z0-9_-]", "_", nettoyer_texte_pdf(recette["titre"])).strip("_") or "recette"
        if FPDF_DISPO:
            pdf_bytes = generer_pdf_recette(recette, ratio, choix_multi)
            st.download_button(
                "📄 Exporter en PDF",
                data=pdf_bytes,
                file_name=f"{nom_fichier_propre}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        else:
            html_fiche = generer_html_imprimable(recette, ratio, choix_multi)
            st.download_button(
                "🖨️ Fiche PDF",
                data=html_fiche,
                file_name=f"{nom_fichier_propre}.html",
                mime="text/html",
                use_container_width=True,
                help="Ouvrez le fichier téléchargé pour l'imprimer ou l'enregistrer en PDF."
            )

    st.write("")

    # Deux colonnes : ingrédients à gauche, préparation à droite
    col_ing, col_prep = st.columns([1, 1.5], gap="large")

    with col_ing:
        with st.container(border=True):
            st.markdown("<div class='section-titre' style='margin-top:0'>🛒 Ingrédients</div>", unsafe_allow_html=True)
            st.write("")
            for idx, ing in enumerate(recette["ingredients"]):
                if ing["qte"] > 0:
                    qte_formatee = format_qty(ing["qte"] * ratio, ing["unite"])
                    texte = f"**{qte_formatee}** {ing['nom']}".strip()
                else:
                    texte = f"{ing['unite']} {ing['nom']}".strip()
                st.checkbox(texte, key=f"chk_{recette['id']}_{idx}")

    with col_prep:
        st.markdown("<div class='section-titre' style='margin-top:0'>👩‍🍳 Préparation</div>", unsafe_allow_html=True)
        st.write("")
        etapes_html = "".join(
            f"<div class='etape'><div class='etape-num'>{i}</div><div class='etape-txt'>{etape_vers_html(etape)}</div></div>"
            for i, etape in enumerate(recette["etapes"], 1)
        )
        st.markdown(etapes_html, unsafe_allow_html=True)

    duree_minuteur = recette.get("minuteur_secondes", 0)
    if duree_minuteur > 0:
        st.write("")
        mins_init, secs_init = divmod(duree_minuteur, 60)
        label_temps = f"{mins_init} min {secs_init:02d}" if secs_init else f"{mins_init} min"

        with st.container(border=True):
            st.markdown(f"<div class='section-titre' style='margin-top:0'>⏱️ Minuteur de cuisson ({label_temps})</div>", unsafe_allow_html=True)
            st.write("Appuyez sur le bouton ci-dessous pour lancer le décompte :")

            if st.button(f"▶️ Lancer le minuteur ({mins_init}m{secs_init:02d})", type="primary"):
                progress_bar = st.progress(0)
                status_text = st.empty()
                for sec in range(duree_minuteur, -1, -1):
                    mins, secs = divmod(sec, 60)
                    status_text.markdown(f"### Temps restant : **{mins:02d}:{secs:02d}**")
                    progress_bar.progress((duree_minuteur - sec) / duree_minuteur)
                    if sec > 0:
                        time.sleep(1)
                st.success("🔔 C'est prêt !")
                st.balloons()

    st.write("")
    st.info("✨ **Bonne chance et bon appétit !**")

# --- VUE 6 : MODE LISTE DE COURSES ---
elif st.session_state.vue == "courses":
    st.button("⬅️ Retour à l'accueil", on_click=changer_vue, args=("accueil",))
    st.title("🛒 Ma Liste de Courses")

    if not st.session_state.liste_courses:
        st.info("Votre liste de courses est vide. Ouvrez une recette et cochez les ingrédients voulus puis cliquez sur **➕ Ajouter la sélection**.")
    else:
        st.caption(f"Recettes sélectionnées ({len(st.session_state.liste_courses)}) :")
        for idx_r, item in enumerate(st.session_state.liste_courses):
            col_r1, col_r2 = st.columns([4, 1])
            col_r1.markdown(f"- **{item['recette']}** — _{item['portion']}_")
            if col_r2.button("✖️", key=f"del_course_{idx_r}", help="Retirer cette recette"):
                st.session_state.liste_courses.pop(idx_r)
                st.rerun()

        st.divider()
        st.subheader("📋 Ingrédients regroupés")

        totaux = {}
        sans_qte = []
        for item in st.session_state.liste_courses:
            for ing in item["ingredients"]:
                cle = (ing["nom"].strip().lower(), ing["unite"].strip().lower())
                if ing["qte"] > 0:
                    if cle not in totaux:
                        totaux[cle] = {"qte": 0, "unite": ing["unite"], "nom": ing["nom"]}
                    totaux[cle]["qte"] += ing["qte"]
                else:
                    texte_libre = f"{ing['unite']} {ing['nom']}".strip()
                    if texte_libre not in sans_qte:
                        sans_qte.append(texte_libre)

        lignes_export = []
        for idx_t, (_, data) in enumerate(totaux.items()):
            ligne = f"{data['qte']} {data['unite']} {data['nom']}".strip()
            lignes_export.append(f"- {ligne}")
            st.checkbox(f"**{data['qte']} {data['unite']}** {data['nom']}".strip(), key=f"chk_course_tot_{idx_t}")

        for idx_s, texte_libre in enumerate(sans_qte):
            lignes_export.append(f"- {texte_libre}")
            st.checkbox(texte_libre, key=f"chk_course_free_{idx_s}")

        st.divider()
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            texte_courses = "MA LISTE DE COURSES\n\n" + "\n".join(lignes_export)
            st.download_button(
                "📥 Télécharger la liste (.txt)",
                data=texte_courses,
                file_name="liste_de_courses.txt",
                mime="text/plain",
                use_container_width=True,
                type="primary"
            )
        with col_c2:
            if st.button("🗑️ Vider toute la liste", use_container_width=True):
                st.session_state.liste_courses = []
                st.rerun()

# --- VUE 7 : PAGE D'ADMINISTRATION PROTÉGÉE PAR MOT DE PASSE ---
elif st.session_state.vue == "admin":
    st.button("⬅️ Retour à l'accueil", on_click=changer_vue, args=("accueil",))
    st.title("🔐 Administration")

    if not st.session_state.admin_authentifie:
        st.info("Cette section est réservée à l'administrateur du carnet.")
        with st.form("form_login_admin"):
            mdp_saisi = st.text_input("Mot de passe administrateur", type="password")
            valider_mdp = st.form_submit_button("🔓 Se connecter", use_container_width=True, type="primary")
            if valider_mdp:
                if mdp_saisi == MOT_DE_PASSE_ADMIN:
                    st.session_state.admin_authentifie = True
                    redir_vue = st.session_state.admin_redirect_vue
                    redir_rid = st.session_state.admin_redirect_recette_id
                    st.session_state.admin_redirect_vue = None
                    st.session_state.admin_redirect_recette_id = None
                    if redir_vue == "modifier" and redir_rid:
                        changer_vue("modifier", None, redir_rid)
                    elif redir_vue == "ajouter":
                        changer_vue("ajouter")
                    st.rerun()
                else:
                    st.error("Mot de passe incorrect.")
    else:
        col_top1, col_top2 = st.columns([3, 1.3])
        with col_top1:
            st.success("✅ Session administrateur active")
        with col_top2:
            if st.button("🔒 Verrouiller", use_container_width=True):
                st.session_state.admin_authentifie = False
                st.session_state.confirm_delete = False
                st.rerun()

        st.divider()

        # 1. APPARENCE
        with st.container(border=True):
            st.subheader("🎨 Apparence")
            st.selectbox(
                "Thème de couleurs",
                options=list(THEMES.keys()),
                key="theme_choisi"
            )

        st.write("")

        # 2. SAUVEGARDE GITHUB
        with st.container(border=True):
            st.subheader("💾 Sauvegarde GitHub")
            if st.session_state.modifs_en_attente:
                st.warning("⚠️ Modifications non sauvegardées ! Téléchargez `recettes.json` et déposez-le sur GitHub.")
            else:
                st.info("Pensez à sauvegarder `recettes.json` sur GitHub après chaque ajout ou modification.")

            json_str = json.dumps(RECETTES, ensure_ascii=False, indent=4)
            st.download_button(
                label="📥 Télécharger recettes.json",
                data=json_str,
                file_name="recettes.json",
                mime="application/json",
                use_container_width=True,
                type="primary",
                on_click=lambda: st.session_state.update({"modifs_en_attente": False})
            )

            with st.expander("❓ Comment mettre à jour sur GitHub ?"):
                st.markdown("""
                1. Cliquez sur **📥 Télécharger recettes.json**.
                2. Ouvrez votre dépôt sur **GitHub.com**.
                3. Cliquez sur **Add file** > **Upload files**.
                4. Glissez le fichier `recettes.json` téléchargé.
                5. Cliquez sur le bouton vert **Commit changes**.
                """)

        st.write("")

        # 3. RESTAURER UN FICHIER
        with st.container(border=True):
            st.subheader("📤 Restaurer un fichier")
            fichier_importe = st.file_uploader("Charger un recettes.json", type=["json"])
            if fichier_importe is not None:
                if st.button("✅ Appliquer ce fichier", use_container_width=True, type="primary"):
                    try:
                        nouvelles_donnees = json.load(fichier_importe)
                        sauvegarder_recettes(nouvelles_donnees)
                        st.session_state.modifs_en_attente = False
                        st.success("Recettes restaurées !")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Fichier invalide : {e}")

# --- REMONTER EN HAUT DE PAGE À CHAQUE CHANGEMENT DE PAGE ---
# (sans ça, Streamlit garde la position de défilement de la page précédente)
signature_page = (
    st.session_state.vue,
    st.session_state.categorie_choisie,
    st.session_state.recette_id_choisie,
)
if st.session_state.get("derniere_page") != signature_page:
    st.session_state.derniere_page = signature_page
    components.html(
        f"""
        <script>
        // {time.time()}
        function remonter() {{
            const doc = window.parent.document;
            const cibles = [
                doc.querySelector('[data-testid="stMain"]'),
                doc.querySelector('section.main'),
                doc.querySelector('.main'),
                doc.scrollingElement,
                doc.documentElement
            ];
            cibles.forEach(function(c) {{ if (c) {{ c.scrollTop = 0; }} }});
            window.parent.scrollTo(0, 0);
        }}
        remonter();
        setTimeout(remonter, 80);
        setTimeout(remonter, 300);
        </script>
        """,
        height=0,
    )
