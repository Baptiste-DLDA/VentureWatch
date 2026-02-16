import streamlit as st
import pandas as pd
import json
import os

st.set_page_config(page_title="VentureWatch - PFE", layout="wide")

st.title("💰 VentureWatch : Veille Levées de Fonds")
st.markdown("Extraction automatique via **Scraping + Llama 3 (Ollama)**")

DATA_FILE = "techcrunch_data_structured_openai_20.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

data = load_data()

# Sidebar pour les actions
with st.sidebar:
    st.header("Actions")
    if st.button("1. Lancer Scraping"):
        with st.spinner("Scraping en cours..."):
            os.system("python web/webscraper.py")
        st.success("Scraping terminé !")
        
    if st.button("2. Lancer Analyse IA (NLP)"):
        with st.spinner("Analyse Llama 3 en cours (ça peut être long)..."):
            os.system("python nlp_processor.py")
        st.success("Analyse terminée !")
        st.rerun()

if not data:
    st.info("Aucune donnée structurée. Lancez le scraping puis l'analyse IA.")
else:
    df = pd.DataFrame(data)

    # --- Section KPIs [cite: 240] ---
    col1, col2, col3 = st.columns(3)
    col1.metric("Levées détectées", len(df))
    # Exemple de KPI simple (nécessite que le montant soit bien converti en float dans le futur)
    col2.metric("Dernière Startup", df.iloc[0]['startup'] if not df.empty else "N/A")
    col3.metric("Source", "TechCrunch")

    st.divider()

    # --- Vue Détaillée ---
    st.subheader("Dernières transactions identifiées")
    
    for index, row in df.iterrows():
        with st.expander(f"{row.get('startup', 'Inconnu')} - {row.get('amount', 'N/A')} {row.get('currency', '')}"):
            c1, c2 = st.columns([2, 1])
            with c1:
                st.markdown(f"**Investisseurs:** {', '.join(row.get('investors', []))}")
                st.markdown(f"**Type:** {row.get('round_type', 'N/A')}")
                st.markdown(f"*Source: [{row['title']}]({row['link']})*")
            with c2:
                st.markdown(f"**Date:** {row['date']}")

    # --- Vue Tabulaire pour analyse [cite: 207] ---
    st.subheader("Base de données brute")
    st.dataframe(df)