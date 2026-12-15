import streamlit as st
import json
import os

# Configuration de la page
st.set_page_config(page_title="Mon Carnet de Recettes", page_icon="🍳", layout="centered")

FICHIER_JSON = "recettes.json"
DOSSIER_IMAGES = "images"
CATEGORIES = ["Entrées", "Plats consistants", "Desserts", "Petites gourmandises"]

# Création automatique du dossier images s'il n'existe pas
os.makedirs(DOSSIER_IMAGES, exist_ok=True)

# --- 1. GESTION DES DONNÉES (JSON & IMAGES) ---
def charger_recettes():
    # Si le fichier n'existe pas encore, on le crée avec une recette d'exemple
    if not os.path.exists(FICHIER_JSON):
        donnees_initiales = [
            {
                "id": 1,
                "categorie": "Desserts",
                "titre": "Mousse au chocolat",
                "temps": "15 min",
                "image": None,
                "ingredients": ["200g de chocolat noir", "6 œufs", "1 pincée de sel"],
                "etapes": ["Faire fondre le chocolat.", "Incorporer les jaunes.", "Monter les blancs en neige et mélanger délicatement."]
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
    # Bouton pour accéder au formulaire d'ajout
    col_btn.write("") 
    col_btn.button("➕ Ajouter", on_click=changer_vue, args=("ajouter",), use_container_width=True)
    
    st.write("Choisis une catégorie pour explorer les plats :")
    
    cols = st.columns(2)
    for index, cat in enumerate(CATEGORIES):
        with cols[index % 2]:
            # Compte le nombre de recettes dans la catégorie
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
        col1, col2 = st.columns(2)
        categorie = col1.selectbox("Catégorie *", CATEGORIES)
        temps = col2.text_input("Temps de préparation", placeholder="Ex: 30 min")
        
        photo = st.file_uploader("Photo du plat (optionnel)", type=["jpg", "jpeg", "png"])
        
        ingredients_txt = st.text_area("Ingrédients (un par ligne) *", placeholder="200g de farine\n3 œufs\n10cl de lait")
        etapes_txt = st.text_area("Étapes de préparation (une par ligne) *", placeholder="Mélanger la farine et les œufs.\nAjouter le lait petit à petit.")
        
        soumis = st.form_submit_button("💾 Enregistrer la recette", use_container_width=True)
        
        if soumis:
            if not titre or not ingredients_txt or not etapes_txt:
                st.error("Merci de remplir au moins le titre, les ingrédients et les étapes.")
            else:
                # Génération d'un nouvel ID unique
                nouvel_id = max([r["id"] for r in RECETTES], default=0) + 1
                
                # Sauvegarde de l'image si fournie
                chemin_image = None
                if photo is not None:
                    extension = photo.name.split(".")[-1]
                    chemin_image = os.path.join(DOSSIER_IMAGES, f"recette_{nouvel_id}.{extension}")
                    with open(chemin_image, "wb") as f:
                        f.write(photo.getbuffer())
                
                # Création de la nouvelle recette
                nouvelle_recette = {
                    "id": nouvel_id,
                    "categorie": categorie,
                    "titre": titre,
                    "temps": temps if temps else "Non précisé",
                    "image": chemin_image,
                    "ingredients": [ligne.strip() for ligne in ingredients_txt.split("\n") if ligne.strip()],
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
        st.info("Aucune recette dans cette catégorie. Clique sur '➕ Ajouter' à l'accueil pour en créer une !")
    else:
        for r in recettes_filtrees:
            with st.container(border=True):
                col_img, col_txt, col_btn = st.columns([1, 2, 1])
                
                # Affichage miniature si une image existe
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

# VUE 4 : DÉTAIL D'UNE RECETTE
elif st.session_state.vue == "recette":
    recette = st.session_state.recette_choisie
    
    col_nav1, col_nav2 = st.columns([1, 3])
    col_nav1.button(f"⬅️ {recette['categorie']}", on_click=changer_vue, args=("categorie", recette['categorie']))
    col_nav2.button("🏠 Accueil", on_click=changer_vue, args=("accueil",))
    
    st.title(recette["titre"])
    st.caption(f"Catégorie : {recette['categorie']} | ⏱️ Préparation : {recette['temps']}")
    
    # Affichage de la grande photo si disponible
    if recette.get("image") and os.path.exists(recette["image"]):
        st.image(recette["image"], use_container_width=True)
        
    st.divider()
    
    col_ing, col_etapes = st.columns([1, 2])
    with col_ing:
        st.subheader("🛒 Ingrédients")
        for ing in recette["ingredients"]:
            st.markdown(f"- {ing}")
            
    with col_etapes:
        st.subheader("👨‍🍳 Préparation")
        for i, etape in enumerate(recette["etapes"], 1):
            st.markdown(f"**{i}.** {etape}")