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
