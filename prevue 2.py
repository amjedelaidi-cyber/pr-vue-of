import streamlit as st
import pandas as pd
import requests

# --- CONFIGURATION PAGE ---
st.set_page_config(page_title="Prévue OF", layout="wide", page_icon="☀️")

# --- PARAMÈTRES FIXES ---
LAT, LON = 32.83, -6.92
P_INSTALLEE = 103.6
PR_THEORIQUE = 0.83

st.title("☀️ Gestionnaire de Production : Prévue OF")

# --- RÉCUPÉRATION DATA ---
@st.cache_data(ttl=3600)
def get_data():
    url = f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}&hourly=global_tilted_irradiance&timezone=auto&forecast_days=14&tilt=30"
    data = requests.get(url).json()
    df = pd.DataFrame({
        "time": pd.to_datetime(data["hourly"]["time"]),
        "gti": data["hourly"]["global_tilted_irradiance"]
    })
    # Agrégation journalière
    df_daily = df.resample('D', on='time').sum() / 1000
    df_daily = df_daily.reset_index()
    df_daily.columns = ['Date', 'GTI_kWh_m2']
    # Calcul de la Prévue OF (Energie = Pdc * GTI * PR)
    df_daily['Prévue OF (MWh)'] = P_INSTALLEE * df_daily['GTI_kWh_m2'] * PR_THEORIQUE
    return df_daily

df_final = get_data()

# --- INTERFACE ---
st.sidebar.header("⚙️ Options")
uploaded_file = st.sidebar.file_uploader("Importer Réel (Excel)", type=['xlsx'])

if uploaded_file:
    df_reel = pd.read_excel(uploaded_file)
    df_reel['Date'] = pd.to_datetime(df_reel['Date'])
    df_final = pd.merge(df_final, df_reel[['Date', 'Réel']], on='Date', how='left')
    df_final['Écart %'] = ((df_final['Réel'] - df_final['Prévue OF (MWh)']) / df_final['Prévue OF (MWh)']) * 100

# Affichage des résultats
st.subheader("Tableau de bord de la Centrale")
st.dataframe(df_final.style.format(precision=2), use_container_width=True)

st.subheader("Analyse Graphique")
cols_to_plot = ['Prévue OF (MWh)']
if 'Réel' in df_final.columns: cols_to_plot.append('Réel')
st.line_chart(df_final.set_index('Date')[cols_to_plot])