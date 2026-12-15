import streamlit as st
import json

# Configuration de la page
st.set_page_config(page_title="Mon Carnet de Recettes", page_icon="🍳", layout="centered")

# --- 1. CHARGEMENT DES DONNÉES ---
# (À remplacer plus tard par la lecture de ton fichier recettes.json)
RECETTES = [
    {
        "id": 1,
        "categorie": "Entrées",
        "titre": "Velouté de potimarron",
        "temps": "30 min",
        "ingredients": ["1 potimarron", "1 oignon", "20cl de crème fraîche", "Sel, poivre"],
        "etapes": ["Couper le potimarron en dés.", "Faire revenir l'oignon, ajouter le potimarron et couvrir d'eau.", "Cuire 20 min, mixer et ajouter la crème."]
    },
    {
        "id": 2,
        "categorie": "Plats consistants",
        "titre": "Blanquette de veau",
        "temps": "1h30",
        "ingredients": ["800g de veau", "3 carottes", "200g de champignons", "Crème et jaune d'œuf"],
        "etapes": ["Faire blanchir la viande.", "Mijoter avec les carottes et le bouillon pendant 1h.", "Lier la sauce avec la crème et le jaune d'œuf."]
    },
    {
        "id": 3,
        "categorie": "Desserts",
        "titre": "Mousse au chocolat",
        "temps": "15 min",
        "ingredients": ["200g de chocolat noir", "6 œufs", "1 pincée de sel"],
        "etapes": ["Faire fondre le chocolat au bain-marie.", "Incorporer les jaunes d'œufs.", "Monter les blancs en neige et les mélanger délicatement."]
    },
    {
        "id": 4,
        "categorie": "Petites gourmandises",
        "titre": "Cookies aux pépites de chocolat",
        "temps": "20 min",
        "ingredients": ["250g de farine", "125g de beurre mou", "100g de sucre", "1 œuf", "150g de pépites"],
        "etapes": ["Mélanger le beurre et le sucre.", "Ajouter l'œuf puis la farine et les pépites.", "Former des boules et cuire 10 min à 180°C."]
    }
]

CATEGORIES = ["Entrées", "Plats consistants", "Desserts", "Petites gourmandises"]

# --- 2. GESTION DE LA NAVIGATION (Session State) ---
if "vue" not in st.session_state:
    st.session_state.vue = "accueil"
if "categorie_choisie" not in st.session_state:
    st.session_state.categorie_choisie = None
if "recette_choisie" not in st.session_state:
    st.session_state.recette_choisie = None

def aller_accueil():
    st.session_state.vue = "accueil"
    st.session_state.categorie_choisie = None
    st.session_state.recette_choisie = None

def aller_categorie(cat):
    st.session_state.vue = "categorie"
    st.session_state.categorie_choisie = cat
    st.session_state.recette_choisie = None

def aller_recette(recette):
    st.session_state.vue = "recette"
    st.session_state.recette_choisie = recette

# --- 3. AFFICHAGE DES VUES ---

# VUE 1 : PAGE D'ACCUEIL
if st.session_state.vue == "accueil":
    st.title("📖 Mon Carnet de Recettes")
    st.write("Choisis une catégorie pour explorer les plats :")
    
    # Affichage en grille 2x2
    cols = st.columns(2)
    for index, cat in enumerate(CATEGORIES):
        with cols[index % 2]:
            st.button(
                f"🍽️ {cat}", 
                key=cat, 
                on_click=aller_categorie, 
                args=(cat,), 
                use_container_width=True
            )

# VUE 2 : LISTE DES RECETTES DE LA CATÉGORIE
elif st.session_state.vue == "categorie":
    st.button("⬅️ Retour à l'accueil", on_click=aller_accueil)
    st.title(f"Catégorie : {st.session_state.categorie_choisie}")
    
    # Filtrer les recettes
    recettes_filtrees = [r for r in RECETTES if r["categorie"] == st.session_state.categorie_choisie]
    
    if not recettes_filtrees:
        st.info("Aucune recette dans cette catégorie pour le moment.")
    else:
        for r in recettes_filtrees:
            with st.container(border=True):
                col1, col2 = st.columns([3, 1])
                col1.subheader(r["titre"])
                col1.caption(f"⏱️ Temps : {r['temps']}")
                col2.button("Voir", key=f"rec_{r['id']}", on_click=aller_recette, args=(r,), use_container_width=True)

# VUE 3 : DÉTAIL D'UNE RECETTE
elif st.session_state.vue == "recette":
    recette = st.session_state.recette_choisie
    
    # Boutons de navigation
    col_nav1, col_nav2 = st.columns([1, 3])
    col_nav1.button(f"⬅️ {recette['categorie']}", on_click=aller_categorie, args=(recette['categorie'],))
    col_nav2.button("🏠 Accueil", on_click=aller_accueil)
    
    st.title(recette["titre"])
    st.caption(f"Catégorie : {recette['categorie']} | ⏱️ Préparation : {recette['temps']}")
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
