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
            "image": "data:image/jpeg;base64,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",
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
        },
        {
            "id": 29,
            "categorie": "Cocktail - Boissons",
            "titre": "Sangria",
            "sous_titre": "Facile - à préparer quelques heures à l'avance",
            "temps": "10 min + 4 h de macération",
            "base_qte": 8,
            "base_unite": "p",
            "minuteur_secondes": 0,
            "image": "data:image/jpeg;base64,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",
            "ingredients": [
                {"qte": 200, "unite": "cl", "nom": "de vin rouge corsé"},
                {"qte": 2, "unite": "", "nom": "citrons"},
                {"qte": 4, "unite": "", "nom": "oranges"},
                {"qte": 1, "unite": "pincée", "nom": "de cannelle"},
                {"qte": 1, "unite": "petit verre", "nom": "de cognac"},
                {"qte": 4, "unite": "c. à soupe", "nom": "de sucre cristallisé (4 à 5 pour 8 personnes)"},
                {"qte": 0, "unite": "", "nom": "Glaçons en quantité"}
            ],
            "etapes": [
                "**Vin :** Verser le vin dans un grand saladier (de préférence un Rioja espagnol, à défaut un vin d'Algérie).",
                "**Fruits :** Couper les citrons et les oranges en rondelles et les ajouter au vin.",
                "**Parfumer :** Ajouter le sucre, la cannelle et le cognac.",
                "**Macérer :** Laisser macérer **4 heures**.",
                "**Servir :** Un peu avant de servir, ajouter de nombreux glaçons.",
                "**Variante :** Ajouter des fruits frais (prunes, fraises, framboises, groseilles), des grains de grenade ou des pêches pelées en tranches."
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
                if not any("sangria" in r.get("titre", "").lower() for r in donnees):
                    sangria_defaut = next((item for item in donnees_par_defaut() if "sangria" in item.get("titre", "").lower()), None)
                    if sangria_defaut:
                        sangria_copie = dict(sangria_defaut)
                        sangria_copie["id"] = max([r.get("id", 0) for r in donnees], default=0) + 1
                        donnees.append(sangria_copie)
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
