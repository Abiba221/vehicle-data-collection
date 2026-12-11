
import re
import shutil

import streamlit as st
import pandas as pd
import sqlite3
from pathlib import Path

# Application settings
st.set_page_config(
    page_title="Vehicle Data Collection",
    page_icon="🚗",
    layout="wide"
)

# File paths
BASE_DIR = Path(__file__).parent

# Load cleaned datasets
df_dakar = pd.read_csv(BASE_DIR / "dakar_auto_final_cleaned.csv")
df_gaaraas = pd.read_csv(BASE_DIR / "gaaraas_cleaned.csv")

# Load raw datasets from Colab
df_dakar_raw = pd.read_csv(BASE_DIR / "dakar_auto_raw.csv")
df_gaaraas_raw = pd.read_csv(BASE_DIR / "gaaraas-2026-12-10.csv")

# Load raw datasets collected with Web Scraper
df_dakar_webscraper = pd.read_csv(
    BASE_DIR / "dakar-auto-com-2026-12-09 (1).csv"
)

df_gaaraas_webscraper = pd.read_csv(
    BASE_DIR / "gaaraas-2026-12-10 (1).csv"
)

# Connect to SQLite database
conn = sqlite3.connect(BASE_DIR / "Dakar_Auto.db")

# Read SQL tables
sql_dakar = pd.read_sql_query(
    "SELECT * FROM Dakar_Auto_table", conn
)
sql_gaaraas = pd.read_sql_query(
    "SELECT * FROM Gaaraas_table", conn
)


# ---------------------------------------------------------------------------
# Live scraping of Dakar-Auto with Selenium
# ---------------------------------------------------------------------------
SCRAPE_COLUMNS = [
    "brand", "model", "year", "condition", "price", "mileage",
    "transmission", "fuel_type", "seller", "image_url", "vehicle_category",
]


def to_int(text):
    """Keep only the digits of a text and return an integer (or None)."""
    digits = re.sub(r"\D", "", str(text))
    return int(digits) if digits else None


def get_driver():
    """Start a headless Chrome (works on Streamlit Cloud with packages.txt)."""
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1280,1000")
    options.page_load_strategy = "eager"

    chrome_bin = (
        shutil.which("chromium")
        or shutil.which("chromium-browser")
        or shutil.which("google-chrome")
    )
    driver_bin = shutil.which("chromedriver")
    if chrome_bin:
        options.binary_location = chrome_bin
    service = Service(driver_bin) if driver_bin else Service()
    return webdriver.Chrome(service=service, options=options)


def parse_container(container, by):
    """Extract one listing from a Selenium container element."""

    def text_of(css):
        try:
            return " ".join(
                container.find_element(by.CSS_SELECTOR, css).text.split()
            )
        except Exception:
            return ""

    title = text_of("h2.listing-card__header__title")
    parts = title.split()
    condition = text_of("small.badge")

    attributes = [
        " ".join(a.text.split())
        for a in container.find_elements(
            by.CSS_SELECTOR, "li.listing-card__attribute"
        )
    ]
    mileage = next((a for a in attributes if "km" in a), "")
    transmission = next(
        (a for a in attributes if a in ("Automatique", "Manuelle")), ""
    )
    others = [
        a for a in attributes
        if not a.startswith("Ref") and "km" not in a
        and a not in ("Automatique", "Manuelle")
    ]

    try:
        image_url = container.find_element(
            by.CSS_SELECTOR, "img"
        ).get_attribute("src")
    except Exception:
        image_url = ""

    category = text_of("h4.listing-card__header__category")
    seller = text_of("p.time-author a")
    if seller.startswith("Par "):
        seller = seller[4:]

    return {
        "brand": parts[0] if parts else "",
        "model": parts[1] if len(parts) > 1 else "",
        "year": to_int(parts[-1]) if parts else None,
        "condition": condition,
        "price": to_int(text_of("h3.listing-card__header__price")),
        "mileage": to_int(mileage),
        "transmission": transmission,
        "fuel_type": others[0] if others else "",
        "seller": seller,
        "image_url": image_url,
        "vehicle_category": category.replace(condition, "").strip(),
    }


def scrape_dakar_auto(start_page, n_pages, on_progress=None):
    """Scrape n_pages pages of Dakar-Auto starting at start_page."""
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    rows = []
    driver = get_driver()
    try:
        for i in range(n_pages):
            page_number = start_page + i
            driver.get(
                "https://dakar-auto.com/senegal/voitures-4"
                f"?&page={page_number}"
            )
            css = "div.listings-cards__list-item"
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, css))
                )
            except Exception:
                pass
            for container in driver.find_elements(By.CSS_SELECTOR, css):
                try:
                    rows.append(parse_container(container, By))
                except Exception:
                    continue
            if on_progress:
                on_progress(i + 1, n_pages, len(rows))
    finally:
        driver.quit()
    return pd.DataFrame(rows, columns=SCRAPE_COLUMNS)


# Application title
st.title("Vehicle Data Collection")
st.write("Data collection and analysis of vehicle listings in Senegal")

# Navigation
st.sidebar.title("Navigation")

page = st.sidebar.selectbox(
    "Choose a page",
    [
        "Home", "Dakar-Auto", "Gaaraas", "Dashboard",
        "Scrape Dakar-Auto", "Evaluation Forms",
    ]
)

# Home page
if page == "Home":
    st.header("Welcome")
    st.write(
        "This application presents vehicle data collected "
        "from Dakar-Auto and Gaaraas."
    )

# Dakar-Auto page
elif page == "Dakar-Auto":
    st.header("Dakar-Auto")
    st.subheader("Dakar-Auto vehicle data")
    st.write(f"Total vehicles: {len(df_dakar)}")
    st.dataframe(df_dakar)

    st.subheader("Download raw data")

    st.download_button(
        "Download Dakar-Auto raw data (Colab)",
        df_dakar_raw.to_csv(index=False),
        file_name="dakar_auto_raw.csv",
        mime="text/csv"
    )

    st.download_button(
        "Download Dakar-Auto raw data (Web Scraper)",
        df_dakar_webscraper.to_csv(index=False),
        file_name="dakar_auto_webscraper_raw.csv",
        mime="text/csv"
    )

# Gaaraas page
elif page == "Gaaraas":
    st.header("Gaaraas")
    st.subheader("Gaaraas vehicle data")
    st.write(f"Total vehicles: {len(df_gaaraas)}")
    st.dataframe(df_gaaraas)

    st.subheader("Download raw data")

    st.download_button(
        "Download Gaaraas raw data (Colab)",
        df_gaaraas_raw.to_csv(index=False),
        file_name="gaaraas_raw.csv",
        mime="text/csv"
    )

    st.download_button(
        "Download Gaaraas raw data (Web Scraper)",
        df_gaaraas_webscraper.to_csv(index=False),
        file_name="gaaraas_webscraper_raw.csv",
        mime="text/csv"
    )

# Dashboard page
elif page == "Dashboard":
    st.header("Data Dashboard")
    st.subheader("Overview of collected data")

    col1, col2, col3 = st.columns(3)

    col1.metric("Dakar-Auto", len(df_dakar))
    col2.metric("Gaaraas", len(df_gaaraas))
    col3.metric(
        "Total vehicles",
        len(df_dakar) + len(df_gaaraas)
    )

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
    ]).dropna()

    brand_counts = all_brands.value_counts().head(10)
    st.bar_chart(brand_counts)

    st.subheader("SQL Database")
    st.write("Data successfully retrieved from SQLite.")

    col1, col2 = st.columns(2)
    col1.metric("Dakar-Auto SQL records", len(sql_dakar))
    col2.metric("Gaaraas SQL records", len(sql_gaaraas))

# Scrape Dakar-Auto page (live scraping with Selenium)
elif page == "Scrape Dakar-Auto":
    st.header("Scrape Dakar-Auto")
    st.write(
        "Scrape listings from several pages of dakar-auto.com "
        "directly from this app (Selenium)."
    )

    col1, col2 = st.columns(2)
    start_page = col1.number_input(
        "First page", min_value=1, max_value=2780, value=1, step=1
    )
    n_pages = col2.number_input(
        "Number of pages (20 listings per page, max 20 pages)",
        min_value=1, max_value=20, value=3, step=1
    )
    save_to_db = st.checkbox("Also save the results in the SQLite database")

    if st.button("Start scraping"):
        progress = st.progress(0.0)
        status = st.empty()

        def on_progress(done, total, count):
            progress.progress(done / total)
            status.write(f"Page {done}/{total} done - {count} listings")

        try:
            with st.spinner("Scraping in progress, please wait..."):
                st.session_state["scraped"] = scrape_dakar_auto(
                    int(start_page), int(n_pages), on_progress
                )
        except Exception as error:
            st.session_state.pop("scraped", None)
            st.error(
                "Scraping could not run on this server "
                f"(browser unavailable?). Details: {error}"
            )
        else:
            if save_to_db:
                try:
                    st.session_state["scraped"].to_sql(
                        "Dakar_Auto_scraped", conn,
                        if_exists="replace", index=False
                    )
                    st.success("Results saved in table Dakar_Auto_scraped.")
                except Exception as error:
                    st.warning(f"Could not save to the database: {error}")

    if "scraped" in st.session_state:
        df_scraped = st.session_state["scraped"]
        st.success(f"{len(df_scraped)} listings scraped.")
        st.dataframe(df_scraped)
        st.download_button(
            "Download scraped data (CSV)",
            df_scraped.to_csv(index=False),
            file_name="dakar_auto_scraped.csv",
            mime="text/csv"
        )

# Evaluation Forms page
elif page == "Evaluation Forms":
    st.header("Evaluation Forms")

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

conn.close()
