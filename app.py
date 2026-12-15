import time
import streamlit as st

st.set_page_config(
    page_title="Galette de Maman",
    page_icon="🧇",
    layout="centered",
)
st.title("🧇 Galettes de Maman")
st.divider()
# --- Calculateur de proportions ---
st.subheader("⚖️ Ajuster les quantités")
ratio = st.slider(
    "Multiplicateur de la recette (1.0 = recette originale pour 1 kg de farine)",
    min_value=0.25,  # Doit être un float (ex: 0.25 ou 0.5)
    max_value=5.0,   # Mettre 5.0 et non 5
    value=1.0,       # Mettre 1.0 et non 1
    step=0.25,       # Float
)
def format_qty(val, unit=""):
    if val.is_integer():
        return f"{int(val)} {unit}".strip()
    return f"{val:.2f} {unit}".strip()
# --- Ingrédients ---
st.subheader("🛒 Ingrédients")

ingredients = [
    f"**{format_qty(1000 * ratio, 'g')}** de farine fermentante (soit {format_qty(1 * ratio, 'kg')})",
    f"**{format_qty(10 * ratio, 'œufs')}** (blancs et jaunes séparés)",
    f"**{format_qty(700 * ratio, 'g')}** de sucre",
    f"**{format_qty(750 * ratio, 'g')}** de beurre fondu",
    f"**{format_qty(1 * ratio, 'bonne tasse')}** de lait",
    f"**{format_qty(1 * ratio, 'pincée')}** de sel",
    f"**{format_qty(2 * ratio, 'cuillères')}** d'huile",
]
for item in ingredients:
    st.checkbox(item, key=item)

st.divider()

# --- Préparation ---
st.subheader("👩‍🍳 Préparation")

st.markdown("""
1. **Préparer les œufs :** Séparer les blancs d'œufs des jaunes et battre les blancs en neige.
2. **Mélanger la pâte :** Incorporer tous les éléments ensemble en ajoutant le beurre fondu petit à petit.
3. **Alléger :** Terminer en incorporant délicatement les blancs battus en neige.
4. **Repos :** Laisser reposer la pâte **une nuit si possible** dans un endroit pas trop froid.
5. **Cuisson :** Compter **1 minute 30** entre chaque galette, montre en main *(déterminé par Maman)*.
""")

st.divider()

# --- Minuteur intégré pour la cuisson ---
st.subheader("⏱️ Minuteur de cuisson (1 min 30)")
st.write("Appuyez sur le bouton ci-dessous dès que vous fermez le gaufrier :")

if st.button("▶️ Lancer le minuteur (1m30)"):
    progress_bar = st.progress(0)
    status_text = st.empty()
    total_seconds = 90
    for sec in range(total_seconds, -1, -1):
        mins, secs = divmod(sec, 60)
        status_text.markdown(f"### Temps restant : **{mins:02d}:{secs:02d}**")
        progress_bar.progress((total_seconds - sec) / total_seconds)
        if sec > 0:
            time.sleep(1)
    st.success("🔔 C'est prêt ! Retirez la galette !")
    st.balloons()

st.divider()
st.info("✨ **Bonne chance et bon appétit !**")
