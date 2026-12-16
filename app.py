import streamlit as st
import json
import os
import time
import base64
import re
from io import BytesIO

try:
    from fpdf import FPDF
    FPDF_DISPO = True
except ImportError:
    FPDF_DISPO = False

st.set_page_config(page_title="Mon Carnet de Recettes", page_icon="🍳", layout="centered")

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
    st.session_state.theme_choisi = "Terracotta & Crème (Chaleureux)"

t = THEMES[st.session_state.theme_choisi]

LOGO_DESSERTS_B64 = "data:image/png;base64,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"

# --- CSS DYNAMIQUE SELON LE THÈME ---
st.markdown(f"""
<style>
    .stApp {{
        background-color: {t["bg"]};
        color: {t["text"]};
    }}
    [data-testid="stSidebar"] {{
        background-color: {t["sec_bg"]};
    }}
    h1, h2, h3, h4, p, label, .stMarkdown {{
        color: {t["text"]};
    }}
    .banniere-carnet {{
        background: linear-gradient(135deg, {t["primary"]} 0%, {t["grad_end"]} 100%);
        padding: 1.5rem 2rem;
        border-radius: 16px;
        color: #FFFFFF !important;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.12);
    }}
    .banniere-carnet h1,
    .banniere-carnet p,
    .banniere-carnet span,
    .banniere-carnet div {{
        color: #FFFFFF !important;
    }}
    .banniere-carnet h1 {{
        margin: 0;
        font-size: 2rem;
    }}
    .banniere-carnet p {{
        opacity: 0.95;
        margin: 0.4rem 0 0 0;
        font-size: 1rem;
    }}
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: {t["card_bg"]};
        border-color: {t["border"]} !important;
        border-radius: 14px !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    }}
    div.stButton > button,
    div.stDownloadButton > button,
    div[data-testid="stFormSubmitButton"] > button {{
        border-radius: 12px;
        font-weight: 600;
        padding: 0.6rem 1rem;
        border: 1px solid {t["border"]};
        transition: all 0.2s ease;
    }}
    div.stButton > button:hover,
    div.stDownloadButton > button:hover,
    div[data-testid="stFormSubmitButton"] > button:hover {{
        transform: translateY(-2px);
        border-color: {t["primary"]};
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.08);
    }}
    div.stButton > button[kind="secondary"],
    div.stButton > button[data-testid="stBaseButton-secondary"],
    div.stDownloadButton > button[kind="secondary"],
    div.stDownloadButton > button[data-testid="stBaseButton-secondary"] {{
        background-color: #FFFFFF !important;
        border: 2px solid #000000 !important;
        color: #000000 !important;
    }}
    div.stButton > button[kind="secondary"] *,
    div.stButton > button[data-testid="stBaseButton-secondary"] *,
    div.stDownloadButton > button[kind="secondary"] *,
    div.stDownloadButton > button[data-testid="stBaseButton-secondary"] * {{
        color: #000000 !important;
    }}
    div.stButton > button[kind="secondary"]:hover,
    div.stButton > button[data-testid="stBaseButton-secondary"]:hover {{
        background-color: #F4F4F4 !important;
        border-color: #000000 !important;
    }}
    div.stButton > button[kind="primary"],
    div.stButton > button[data-testid="stBaseButton-primary"],
    div.stDownloadButton > button[kind="primary"],
    div.stDownloadButton > button[data-testid="stBaseButton-primary"],
    div[data-testid="stFormSubmitButton"] > button,
    div[data-testid="stFormSubmitButton"] > button[kind="primary"],
    div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"],
    button[kind="primaryFormSubmit"],
    button[data-testid="stBaseButton-primaryFormSubmit"] {{
        background-color: {t["primary"]} !important;
        color: #FFFFFF !important;
        border: none !important;
    }}
    div.stButton > button[kind="primary"] *,
    div.stButton > button[data-testid="stBaseButton-primary"] *,
    div.stDownloadButton > button[kind="primary"] *,
    div.stDownloadButton > button[data-testid="stBaseButton-primary"] *,
    div[data-testid="stFormSubmitButton"] > button *,
    div[data-testid="stFormSubmitButton"] > button[kind="primary"] *,
    div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"] *,
    button[kind="primaryFormSubmit"] *,
    button[data-testid="stBaseButton-primaryFormSubmit"] * {{
        color: #FFFFFF !important;
    }}
    [data-testid="stImage"] img {{
        border-radius: 12px;
        box-shadow: 0 3px 8px rgba(0, 0, 0, 0.08);
        object-fit: cover;
    }}
    div[data-testid="stHorizontalBlock"] .grad-btn-wrap button {{
        padding: 0.45rem 0.2rem !important;
        line-height: 1.2 !important;
        font-size: 0.85rem !important;
        border-radius: 10px !important;
        min-height: 54px !important;
    }}
    /* Bouton catégorie Desserts avec le logo illustré */
    button[key="Desserts"],
    div[class*="st-key-Desserts"] button {{
        background-image: url("{LOGO_DESSERTS_B64}") !important;
        background-repeat: no-repeat !important;
        background-position: 14px center !important;
        background-size: 36px 36px !important;
        padding-left: 58px !important;
        min-height: 54px !important;
    }}
</style>
""", unsafe_allow_html=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FICHIER_JSON = os.path.join(BASE_DIR, "recettes.json")

CATEGORIES_CONFIG = {
    "Entrées": "🥗",
    "Plats consistants": "🍲",
    "Desserts": "",
    "Petites gourmandises": "🍪"
}
CATEGORIES = list(CATEGORIES_CONFIG.keys())

def afficher_badge_categorie(cat, taille=36):
    if cat == "Desserts":
        return f'<img src="{LOGO_DESSERTS_B64}" style="width:{taille}px;height:{taille}px;border-radius:50%;vertical-align:middle;object-fit:cover;box-shadow:0 2px 5px rgba(0,0,0,0.12);" />'
    return CATEGORIES_CONFIG.get(cat, "🍽️")

def format_qty(val, unit=""):
    if val == 0:
        return unit.strip()
    arrondi = max(1, round(float(val)))
    return f"{arrondi} {unit}".strip()

def image_vers_base64(uploaded_file):
    if uploaded_file is None:
        return None
    bytes_data = uploaded_file.getvalue()
    b64 = base64.b64encode(bytes_data).decode()
    mime = uploaded_file.type or "image/jpeg"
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
    pdf.set_text_color(217, 93, 57)
    pdf.cell(0, 12, nettoyer_texte_pdf(recette["titre"]), ln=True)

    pdf.set_font("Helvetica", "I", 10)
    pdf.set_text_color(100, 100, 100)
    if recette.get("sous_titre"):
        pdf.cell(0, 6, nettoyer_texte_pdf(recette["sous_titre"]), ln=True)
    infos = f"Categorie : {recette['categorie']}  |  Temps : {recette['temps']}  |  Portion : {label_portion}"
    pdf.cell(0, 7, nettoyer_texte_pdf(infos), ln=True)
    pdf.ln(4)

    if recette.get("image") and "," in recette["image"]:
        try:
            header, b64data = recette["image"].split(",", 1)
            img_bytes = base64.b64decode(b64data)
            ext = "png" if "png" in header else "jpg"
            img_stream = BytesIO(img_bytes)
            pdf.image(img_stream, x=150, y=15, w=45, type=ext.upper())
        except Exception:
            pass

    pdf.set_draw_color(220, 220, 220)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(43, 33, 24)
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
    img_html = f'<img src="{recette["image"]}" style="max-width:160px;border-radius:10px;float:right;margin-left:15px;">' if recette.get("image") else ""

    return f"""
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <title>{recette['titre']}</title>
        <style>
            body {{ font-family: Arial, sans-serif; color: #2B2118; max-width: 750px; margin: 30px auto; line-height: 1.5; }}
            h1 {{ color: #D95D39; border-bottom: 2px solid #E6D8C7; padding-bottom: 8px; }}
            .meta {{ color: #6E5D4F; font-size: 0.95em; margin-bottom: 20px; }}
            h2 {{ color: #2B2118; margin-top: 25px; }}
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
            "titre": "🧇 Galette de Maman",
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
            "titre": "🍫 Mousse au chocolat",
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
            "titre": "🥧 Tarte aux pommes",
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
        }
    ]

def charger_recettes():
    if os.path.exists(FICHIER_JSON):
        try:
            with open(FICHIER_JSON, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    donnees = donnees_par_defaut()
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

# --- BARRE LATÉRALE : LISTE DE COURSES, APPARENCE & SAUVEGARDE GITHUB ---
with st.sidebar:
    nb_courses = len(st.session_state.liste_courses)
    st.button(
        f"🛒 Liste de courses ({nb_courses})",
        on_click=changer_vue,
        args=("courses",),
        use_container_width=True,
        type="primary" if nb_courses > 0 else "secondary"
    )

    st.divider()
    st.header("🎨 Apparence")
    st.selectbox(
        "Thème de couleurs",
        options=list(THEMES.keys()),
        key="theme_choisi"
    )

    st.divider()
    st.header("💾 Sauvegarde GitHub")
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

    st.divider()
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

# --- VUE 1 : PAGE D'ACCUEIL + BANNIÈRE + RECHERCHE + FILTRE TEMPS ---
if st.session_state.vue == "accueil":
    st.markdown("""
    <div class="banniere-carnet">
        <h1>📖 Mon Carnet de Recettes</h1>
        <p>Toutes mes recettes de famille, gourmandises et petits plats mijotés.</p>
    </div>
    """, unsafe_allow_html=True)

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

    st.write("")

    if recherche.strip() or filtre_temps != "Tous":
        resultats = filtrer_recettes(RECETTES, recherche, filtre_temps)
        st.subheader(f"Résultats ({len(resultats)})")
        if not resultats:
            st.info("Aucune recette ne correspond à vos critères.")
        else:
            for r in resultats:
                badge_html = afficher_badge_categorie(r["categorie"], taille=42)
                with st.container(border=True):
                    col_img, col_txt, col_btn = st.columns([0.8, 2.4, 1])
                    with col_img:
                        if r.get("image"):
                            st.image(r["image"], width=90)
                        else:
                            st.markdown(f"<div style='text-align:center;font-size:2rem;'>{badge_html}</div>", unsafe_allow_html=True)
                    with col_txt:
                        st.subheader(r["titre"])
                        st.caption(f"{r['categorie']}  |  ⏱️ {r['temps']}")
                    with col_btn:
                        st.write("")
                        st.button("Voir", key=f"search_{r['id']}", on_click=changer_vue, args=("recette", None, r["id"]), use_container_width=True, type="primary")
    else:
        st.markdown("### 🍽️ Explorer par catégorie")
        cols = st.columns(2)
        for index, (cat, icone) in enumerate(CATEGORIES_CONFIG.items()):
            with cols[index % 2]:
                nb = len([r for r in RECETTES if r["categorie"] == cat])
                label_btn = f"{cat}  ({nb})" if not icone else f"{icone}  {cat}  ({nb})"
                st.button(
                    label_btn,
                    key=cat,
                    on_click=changer_vue,
                    args=("categorie", cat),
                    use_container_width=True
                )

# --- VUE 2 : FORMULAIRE D'AJOUT ---
elif st.session_state.vue == "ajouter":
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
                    "image": image_vers_base64(photo),
                    "ingredients": parser_ingredients(ingredients_txt),
                    "etapes": [ligne.strip() for ligne in etapes_txt.splitlines() if ligne.strip()]
                }
                RECETTES.append(nouvelle_recette)
                sauvegarder_recettes(RECETTES)
                st.session_state.modifs_en_attente = True
                changer_vue("recette", categorie, nouvel_id)
                st.rerun()

# --- VUE 3 : FORMULAIRE DE MODIFICATION ---
elif st.session_state.vue == "modifier":
    recette = get_recette_par_id(st.session_state.recette_id_choisie)
    if not recette:
        changer_vue("accueil")
        st.rerun()

    st.button("⬅️ Annuler", on_click=changer_vue, args=("recette", recette["categorie"], recette["id"]))
    st.title(f"✏️ Modifier : {recette['titre']}")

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

        photo = st.file_uploader("Remplacer la photo (laisser vide pour conserver l'actuelle)", type=["jpg", "jpeg", "png"])
        supprimer_photo = st.checkbox("Supprimer la photo actuelle") if recette.get("image") else False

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
    badge_html = afficher_badge_categorie(cat_actuelle, taille=42)
    
    st.button("⬅️ Retour à l'accueil", on_click=changer_vue, args=("accueil",))
    st.markdown(f"<h1 style='display:flex;align-items:center;gap:12px;'>{badge_html} <span>{cat_actuelle}</span></h1>", unsafe_allow_html=True)

    recettes_filtrees = [r for r in RECETTES if r["categorie"] == cat_actuelle]

    if not recettes_filtrees:
        st.info("Aucune recette dans cette catégorie. Cliquez sur '➕ Ajouter' sur l'accueil pour en créer une !")
    else:
        for r in recettes_filtrees:
            with st.container(border=True):
                col_img, col_txt, col_btn = st.columns([0.8, 2.4, 1])
                with col_img:
                    if r.get("image"):
                        st.image(r["image"], width=90)
                    else:
                        st.markdown(f"<div style='text-align:center;font-size:2rem;'>{badge_html}</div>", unsafe_allow_html=True)
                with col_txt:
                    st.subheader(r["titre"])
                    st.caption(f"⏱️ {r['temps']}")
                with col_btn:
                    st.write("")
                    st.button("Voir", key=f"rec_{r['id']}", on_click=changer_vue, args=("recette", None, r["id"]), use_container_width=True, type="primary")

# --- VUE 5 : DÉTAIL D'UNE RECETTE + GRADUATIONS CLIQUABLES + EXPORT PDF ---
elif st.session_state.vue == "recette":
    recette = get_recette_par_id(st.session_state.recette_id_choisie)
    if not recette:
        changer_vue("accueil")
        st.rerun()

    badge_petit = afficher_badge_categorie(recette["categorie"], taille=22)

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

    if recette.get("image"):
        col_titre, col_vignette = st.columns([3, 1.2])
        with col_titre:
            st.title(recette["titre"])
            if recette.get("sous_titre"):
                st.caption(recette["sous_titre"])
            st.markdown(f"<p style='font-size:0.9rem;opacity:0.8;'>{badge_petit} Catégorie : {recette['categorie']} &nbsp;|&nbsp; ⏱️ {recette['temps']}</p>", unsafe_allow_html=True)
        with col_vignette:
            st.image(recette["image"], width=160)
    else:
        st.title(recette["titre"])
        if recette.get("sous_titre"):
            st.caption(recette["sous_titre"])
        st.markdown(f"<p style='font-size:0.9rem;opacity:0.8;'>{badge_petit} Catégorie : {recette['categorie']} &nbsp;|&nbsp; ⏱️ {recette['temps']}</p>", unsafe_allow_html=True)

    st.divider()

    st.subheader("⚖️ Ajuster les quantités")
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

    st.caption(f"Cliquez directement sur une graduation pour ajuster les proportions (base : {base_qte}{base_unite}) :")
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

    col_act1, col_act2 = st.columns(2)
    with col_act1:
        if st.button("➕ Ajouter à la liste de courses", use_container_width=True, type="primary"):
            st.session_state.liste_courses.append({
                "recette": recette["titre"],
                "portion": choix_multi,
                "ingredients": [
                    {
                        "qte": max(1, round(ing["qte"] * ratio)) if ing["qte"] > 0 else 0,
                        "unite": ing["unite"],
                        "nom": ing["nom"]
                    }
                    for ing in recette["ingredients"]
                ]
            })
            st.toast(f"Ingrédients de '{recette['titre']}' ajoutés à la liste de courses !", icon="🛒")

    with col_act2:
        nom_fichier_propre = re.sub(r"[^a-zA-Z0-9_-]", "_", nettoyer_texte_pdf(recette["titre"])).strip("_") or "recette"
        if FPDF_DISPO:
            pdf_bytes = generer_pdf_recette(recette, ratio, choix_multi)
            st.download_button(
                "📄 Exporter la fiche en PDF",
                data=pdf_bytes,
                file_name=f"{nom_fichier_propre}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        else:
            html_fiche = generer_html_imprimable(recette, ratio, choix_multi)
            st.download_button(
                "🖨️ Fiche imprimable (PDF)",
                data=html_fiche,
                file_name=f"{nom_fichier_propre}.html",
                mime="text/html",
                use_container_width=True,
                help="Ouvrez le fichier téléchargé pour l'imprimer ou l'enregistrer en PDF."
            )

    st.subheader("🛒 Ingrédients")
    for idx, ing in enumerate(recette["ingredients"]):
        if ing["qte"] > 0:
            qte_formatee = format_qty(ing["qte"] * ratio, ing["unite"])
            texte = f"**{qte_formatee}** {ing['nom']}".strip()
        else:
            texte = f"{ing['unite']} {ing['nom']}".strip()
        st.checkbox(texte, key=f"chk_{recette['id']}_{idx}")

    st.divider()

    st.subheader("👩‍🍳 Préparation")
    for i, etape in enumerate(recette["etapes"], 1):
        st.markdown(f"{i}. {etape}")

    duree_minuteur = recette.get("minuteur_secondes", 0)
    if duree_minuteur > 0:
        st.divider()
        mins_init, secs_init = divmod(duree_minuteur, 60)
        label_temps = f"{mins_init} min {secs_init:02d}" if secs_init else f"{mins_init} min"

        st.subheader(f"⏱️ Minuteur de cuisson ({label_temps})")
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

    st.divider()
    st.info("✨ **Bonne chance et bon appétit !**")

# --- VUE 6 : MODE LISTE DE COURSES ---
elif st.session_state.vue == "courses":
    st.button("⬅️ Retour à l'accueil", on_click=changer_vue, args=("accueil",))
    st.title("🛒 Ma Liste de Courses")

    if not st.session_state.liste_courses:
        st.info("Votre liste de courses est vide. Ouvrez une recette et cliquez sur **➕ Ajouter à la liste de courses** pour y ajouter ses ingrédients.")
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
