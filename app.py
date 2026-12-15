import streamlit as st
import json
import os
import time

# Configuration de la page
st.set_page_config(page_title="Mon Carnet de Recettes", page_icon="🍳", layout="centered")

FICHIER_JSON = "recettes.json"
DOSSIER_IMAGES = "images"
CATEGORIES = ["Entrées", "Plats consistants", "Desserts", "Petites gourmandises"]

os.makedirs(DOSSIER_IMAGES, exist_ok=True)

# --- 1. FONCTIONS UTILITAIRES ---
def format_qty(val, unit=""):
    if val == 0:
        return unit.strip()
    if float(val).is_integer():
        return f"{int(val)} {unit}".strip()
    return f"{val:.2f} {unit}".strip()

def charger_recettes():
    if not os.path.exists(FICHIER_JSON):
        donnees_initiales = [
            {
                "id": 1,
                "categorie": "Petites gourmandises",
                "titre": "🧇 Galette de Maman",
                "sous_titre": "Recette traditionnelle issue de votre document PDF",
                "temps": "Repos 1 nuit + 1m30 / fournée",
                "label_ratio": "Multiplicateur de la recette (1.0 = recette originale pour 1 kg de farine)",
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
                "label_ratio": "Multiplicateur de portions (1.0 = 6 personnes)",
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
            }
        ]
        sauvegarder_recettes(donnees_initiales)
        return donnees_initiales
    
    with open(FICHIER_JSON, "r", encoding="utf-8") as f:
        return json.load(f)

def sauvegarder_recettes(recettes):
    with open(FICHIER_JSON, "w", encoding="utf-8") as f:
        json.dump(recettes, f, ensure_ascii=False, indent=4)

RECETTES = charger_recettes()

# --- 2. GESTION DE LA NAVIGATION ---
if "vue" not in st.session_state:
    st.session_state.vue = "accueil"
if "categorie_choisie" not in st.session_state:
    st.session_state.categorie_choisie = None
if "recette_choisie" not in st.session_state:
    st.session_state.recette_choisie = None

def changer_vue(vue, cat=None, recette=None):
    st.session_state.vue = vue
    if cat is not None:
        st.session_state.categorie_choisie = cat
    if recette is not None:
        st.session_state.recette_choisie = recette

# --- 3. AFFICHAGE DES VUES ---

# VUE 1 : PAGE D'ACCUEIL
if st.session_state.vue == "accueil":
    col_titre, col_btn = st.columns([3, 1])
    col_titre.title("📖 Mon Carnet")
    col_btn.write("") 
    col_btn.button("➕ Ajouter", on_click=changer_vue, args=("ajouter",), use_container_width=True)
    
    st.write("Choisis une catégorie pour explorer les plats :")
    
    cols = st.columns(2)
    for index, cat in enumerate(CATEGORIES):
        with cols[index % 2]:
            nb = len([r for r in RECETTES if r["categorie"] == cat])
            st.button(
                f"🍽️ {cat} ({nb})", 
                key=cat, 
                on_click=changer_vue, 
                args=("categorie", cat), 
                use_container_width=True
            )

# VUE 2 : FORMULAIRE D'AJOUT DE RECETTE
elif st.session_state.vue == "ajouter":
    st.button("⬅️ Annuler et retour", on_click=changer_vue, args=("accueil",))
    st.title("➕ Nouvelle recette")
    
    with st.form("form_recette", clear_on_submit=True):
        titre = st.text_input("Nom du plat *")
        sous_titre = st.text_input("Sous-titre ou origine (optionnel)")
        col1, col2, col3 = st.columns(3)
        categorie = col1.selectbox("Catégorie *", CATEGORIES)
        temps = col2.text_input("Temps global", placeholder="Ex: 30 min")
        minuteur = col3.number_input("Minuteur cuisson (sec)", min_value=0, step=10, value=0)
        
        photo = st.file_uploader("Photo du plat (optionnel)", type=["jpg", "jpeg", "png"])
        
        st.caption("Format ingrédients : `Quantité | Unité | Nom` (ex: `250 | g | de farine` ou `0 | | Sel et poivre`)")
        ingredients_txt = st.text_area("Ingrédients (un par ligne) *", placeholder="200 | g | de chocolat\n4 | œufs | \n1 | pincée | de sel")
        etapes_txt = st.text_area("Étapes de préparation (une par ligne) *", placeholder="Faire fondre le chocolat.\nAjouter les œufs.")
        
        soumis = st.form_submit_button("💾 Enregistrer la recette", use_container_width=True)
        
        if soumis:
            if not titre or not ingredients_txt or not etapes_txt:
                st.error("Merci de remplir au moins le titre, les ingrédients et les étapes.")
            else:
                nouvel_id = max([r["id"] for r in RECETTES], default=0) + 1
                
                chemin_image = None
                if photo is not None:
                    extension = photo.name.split(".")[-1]
                    chemin_image = os.path.join(DOSSIER_IMAGES, f"recette_{nouvel_id}.{extension}")
                    with open(chemin_image, "wb") as f:
                        f.write(photo.getbuffer())
                
                # Parsing des ingrédients structurés
                liste_ingredients = []
                for ligne in ingredients_txt.split("\n"):
                    if ligne.strip():
                        parties = [p.strip() for p in ligne.split("|")]
                        if len(parties) == 3:
                            try:
                                qte = float(parties[0].replace(",", "."))
                            except ValueError:
                                qte = 0
                            liste_ingredients.append({"qte": qte, "unite": parties[1], "nom": parties[2]})
                        else:
                            # Fallback si l'utilisateur n'a pas mis de "|"
                            liste_ingredients.append({"qte": 0, "unite": "", "nom": ligne.strip()})

                nouvelle_recette = {
                    "id": nouvel_id,
                    "categorie": categorie,
                    "titre": titre,
                    "sous_titre": sous_titre,
                    "temps": temps if temps else "Non précisé",
                    "label_ratio": "Multiplicateur de la recette (1.0 = recette originale)",
                    "minuteur_secondes": int(minuteur),
                    "image": chemin_image,
                    "ingredients": liste_ingredients,
                    "etapes": [ligne.strip() for ligne in etapes_txt.split("\n") if ligne.strip()]
                }
                
                RECETTES.append(nouvelle_recette)
                sauvegarder_recettes(RECETTES)
                st.success(f"La recette '{titre}' a bien été ajoutée !")

# VUE 3 : LISTE DES RECETTES DE LA CATÉGORIE
elif st.session_state.vue == "categorie":
    st.button("⬅️ Retour à l'accueil", on_click=changer_vue, args=("accueil",))
    st.title(f"Catégorie : {st.session_state.categorie_choisie}")
    
    recettes_filtrees = [r for r in RECETTES if r["categorie"] == st.session_state.categorie_choisie]
    
    if not recettes_filtrees:
        st.info("Aucune recette dans cette catégorie.")
    else:
        for r in recettes_filtrees:
            with st.container(border=True):
                col_img, col_txt, col_btn = st.columns([1, 2, 1])
                with col_img:
                    if r.get("image") and os.path.exists(r["image"]):
                        st.image(r["image"], use_container_width=True)
                    else:
                        st.markdown("### 🍽️")
                with col_txt:
                    st.subheader(r["titre"])
                    st.caption(f"⏱️ {r['temps']}")
                with col_btn:
                    st.write("")
                    st.button("Voir", key=f"rec_{r['id']}", on_click=changer_vue, args=("recette", None, r), use_container_width=True)

# VUE 4 : DÉTAIL D'UNE RECETTE (Avec calculateur et minuteur)
elif st.session_state.vue == "recette":
    recette = st.session_state.recette_choisie
    
    col_nav1, col_nav2 = st.columns([1, 3])
    col_nav1.button(f"⬅️ {recette['categorie']}", on_click=changer_vue, args=("categorie", recette['categorie']))
    col_nav2.button("🏠 Accueil", on_click=changer_vue, args=("accueil",))
    
    st.title(recette["titre"])
    if recette.get("sous_titre"):
        st.caption(recette["sous_titre"])
    st.caption(f"Catégorie : {recette['categorie']} | ⏱️ {recette['temps']}")
    
    if recette.get("image") and os.path.exists(recette["image"]):
        st.image(recette["image"], use_container_width=True)
        
    st.divider()
    
    # --- Calculateur de proportions ---
    st.subheader("⚖️ Ajuster les quantités")
    ratio = st.slider(
        recette.get("label_ratio", "Multiplicateur de la recette"),
        min_value=0.25,
        max_value=2.0,
        value=1.0,
        step=0.25,
    )
    
    # --- Ingrédients ---
    st.subheader("🛒 Ingrédients")
    for idx, ing in enumerate(recette["ingredients"]):
        if ing["qte"] > 0:
            qte_formatee = format_qty(ing["qte"] * ratio, ing["unite"])
            texte = f"**{qte_formatee}** {ing['nom']}".strip()
        else:
            texte = f"{ing['unite']} {ing['nom']}".strip()
        st.checkbox(texte, key=f"chk_{recette['id']}_{idx}")
        
    st.divider()
    
    # --- Préparation ---
    st.subheader("👩‍🍳 Préparation")
    for i, etape in enumerate(recette["etapes"], 1):
        st.markdown(f"{i}. {etape}")
        
    # --- Minuteur intégré (s'affiche uniquement si minuteur_secondes > 0) ---
    duree_minuteur = recette.get("minuteur_secondes", 0)
    if duree_minuteur > 0:
        st.divider()
        mins_init, secs_init = divmod(duree_minuteur, 60)
        label_temps = f"{mins_init} min {secs_init:02d}" if secs_init else f"{mins_init} min"
        
        st.subheader(f"⏱️ Minuteur de cuisson ({label_temps})")
        st.write("Appuyez sur le bouton ci-dessous pour lancer le décompte :")
        
        if st.button(f"▶️ Lancer le minuteur ({mins_init}m{secs_init:02d})"):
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
