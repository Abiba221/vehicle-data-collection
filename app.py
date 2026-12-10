import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Vehicle Data Collection",
    page_icon="🚗",
    layout="wide"
)

st.title("Vehicle Data Collection")
st.write("Data collection and analysis of vehicle listings in Senegal")

st.sidebar.title("Navigation")

page = st.sidebar.selectbox(
    "Choose a page",
    ["Home", "Dakar-Auto", "Gaaraas", "Dashboard", "Evaluation Forms"]
)

if page == "Home":
    st.header("Welcome")
    st.write("This application presents vehicle data collected from Dakar-Auto and Gaaraas.")

elif page == "Dakar-Auto":
    st.header("Dakar-Auto")

elif page == "Gaaraas":
    st.header("Gaaraas")

elif page == "Dashboard":
    st.header("Data Dashboard")

elif page == "Evaluation Forms":
    st.header("Evaluation Forms")

# Load cleaned datasets
df_dakar = pd.read_csv("dakar_auto_cleaned.csv")
df_gaaraas = pd.read_csv("gaaraas_cleaned.csv")

# Display datasets
if page == "Dakar-Auto":
    st.subheader("Dakar-Auto vehicle data")
    st.write(f"Total vehicles: {len(df_dakar)}")
    st.dataframe(df_dakar)

elif page == "Gaaraas":
    st.subheader("Gaaraas vehicle data")
    st.write(f"Total vehicles: {len(df_gaaraas)}")
    st.dataframe(df_gaaraas)

elif page == "Dashboard":
    st.subheader("Overview of collected data")

    col1, col2, col3 = st.columns(3)

    col1.metric("Dakar-Auto", len(df_dakar))
    col2.metric("Gaaraas", len(df_gaaraas))
    col3.metric("Total vehicles", len(df_dakar) + len(df_gaaraas))

# Load raw datasets
df_dakar_raw = pd.read_csv("dakar_auto_raw.csv")
df_gaaraas_raw = pd.read_csv("gaaraas-2026-12-10.csv")

# Download raw data
if page == "Dakar-Auto":
    st.subheader("Download raw data")
    st.download_button(
        "Download Dakar-Auto raw data",
        df_dakar_raw.to_csv(index=False),
        file_name="dakar_auto_raw.csv",
        mime="text/csv"
    )

elif page == "Gaaraas":
    st.subheader("Download Gaaraas raw data")
    st.download_button(
        "Download Gaaraas raw data",
        df_gaaraas_raw.to_csv(index=False),
        file_name="gaaraas_raw.csv",
        mime="text/csv"
    )

# Dashboard charts
if page == "Dashboard":
    st.subheader("Vehicle distribution by source")

    source_data = pd.DataFrame({
        "Source": ["Dakar-Auto", "Gaaraas"],
        "Vehicles": [len(df_dakar), len(df_gaaraas)]
    })

    st.bar_chart(source_data.set_index("Source"))

    st.subheader("Top 10 vehicle brands")

    all_brands = pd.concat([
        df_dakar["brand"],
        df_gaaraas["brand"]
    ])

    brand_counts = all_brands.value_counts().head(10)

    st.bar_chart(brand_counts)

# Evaluation forms
if page == "Evaluation Forms":
    st.subheader("Application Evaluation")

    st.write("Please choose a form to evaluate the application.")

    st.markdown("### KoboToolbox")
    st.link_button(
        "Open KoboToolbox Form",
        "https://ee.kobotoolbox.org/x/bd2G0UaT"
    )

    st.markdown("### Google Forms")
    st.link_button(
        "Open Google Forms",
        "https://docs.google.com/forms/d/e/1FAIpQLSfKO8ry_lCg3DHLLNtxG2A55PNZx41fSRloLLGRivdBDJrhsA/viewform"
    )

# Connect to SQLite database
import sqlite3

conn = sqlite3.connect("Dakar_Auto.db")

# Read data from SQL tables
sql_dakar = pd.read_sql_query("SELECT * FROM Dakar_Auto_table", conn)
sql_gaaraas = pd.read_sql_query("SELECT * FROM Gaaraas_table", conn)

if page == "Dashboard":
    st.subheader("SQL Database")
    st.write("Data successfully retrieved from SQLite.")

    col1, col2 = st.columns(2)
    col1.metric("Dakar-Auto SQL records", len(sql_dakar))
    col2.metric("Gaaraas SQL records", len(sql_gaaraas))

conn.close()
