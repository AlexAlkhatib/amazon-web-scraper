# ============================================================
# APPLICATION STREAMLIT - AMAZON WEB SCRAPER
# ============================================================

import streamlit as st
import pandas as pd
import requests
from bs4 import BeautifulSoup
from datetime import date
from urllib.parse import urlparse

# ------------------------------------------------------------
# 1. CONFIGURATION DE LA PAGE
# ------------------------------------------------------------

st.set_page_config(
    page_title="Amazon Web Scraper",
    page_icon="⛏️",
    layout="wide"
)

# Titre et description
st.title("⛏️ Amazon Web Scraper")

st.write(
    "Cette application permet de récupérer le nom et le prix "
    "d'un produit Amazon et de suivre son évolution."
)

st.divider()


# ------------------------------------------------------------
# 2. INITIALISER L'HISTORIQUE
# ------------------------------------------------------------

# Conserver les résultats pendant la session Streamlit
if "history" not in st.session_state:
    st.session_state["history"] = pd.DataFrame(
        columns=["Title", "Price", "Date", "URL"]
    )


# ------------------------------------------------------------
# 3. FONCTION DE SCRAPING
# ------------------------------------------------------------

def check_price(url):

    # Vérifier que l'URL provient bien d'Amazon
    parsed_url = urlparse(url)

    if parsed_url.scheme not in ["http", "https"]:
        raise ValueError("L'URL doit commencer par http:// ou https://.")

    if not (
        parsed_url.hostname == "amazon.fr"
        or parsed_url.hostname.endswith(".amazon.fr")
    ):
        raise ValueError("Veuillez utiliser une URL Amazon.fr.")

    # Définir les en-têtes HTTP
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "fr-FR,fr;q=0.9"
    }

    # Envoyer une requête au site Amazon
    response = requests.get(
        url,
        headers=headers,
        timeout=20
    )

    # Vérifier la réponse du serveur
    response.raise_for_status()

    # Analyser le contenu HTML
    soup = BeautifulSoup(response.content, "html.parser")

    # Récupérer le titre du produit
    title_element = soup.find(id="productTitle")

    if title_element is None:
        raise ValueError(
            "Impossible de trouver le titre. "
            "Amazon a peut-être bloqué la requête."
        )

    title = title_element.get_text(strip=True)

    # Récupérer le prix du produit
    price_element = soup.find(
        id="apex-pricetopay-accessibility-label"
    )

    # Essayer un autre sélecteur si le premier est absent
    if price_element is None:
        price_element = soup.select_one(
            "#corePrice_feature_div .a-price .a-offscreen"
        )

    if price_element is None:
        raise ValueError(
            "Impossible de récupérer le prix du produit."
        )

    price = price_element.get_text(strip=True)

    # Enregistrer la date de collecte
    today = date.today()

    # Retourner les informations collectées
    return {
        "Title": title,
        "Price": price,
        "Date": today,
        "URL": url
    }


# ------------------------------------------------------------
# 4. INTERFACE DE SAISIE DE L'URL
# ------------------------------------------------------------

st.header("🔎 Rechercher un produit")

url = st.text_input(
    "Entrez l'URL du produit Amazon.fr :",
    placeholder="https://www.amazon.fr/dp/..."
)

# Bouton pour lancer le scraping
if st.button("Lancer le scraping", type="primary"):

    if not url.strip():

        st.warning("Veuillez saisir une URL Amazon.")

    else:

        try:
            with st.spinner("Récupération des informations..."):

                # Appeler la fonction de scraping
                product = check_price(url.strip())

                # Ajouter le résultat à l'historique
                new_data = pd.DataFrame([product])

                st.session_state["history"] = pd.concat(
                    [
                        st.session_state["history"],
                        new_data
                    ],
                    ignore_index=True
                )

            st.success("Produit récupéré avec succès !")

        except requests.RequestException as e:

            st.error(
                f"Erreur lors de la connexion à Amazon : {e}"
            )

        except ValueError as e:

            st.warning(str(e))

        except Exception as e:

            st.error(f"Une erreur est survenue : {e}")


# ------------------------------------------------------------
# 5. AFFICHER LES INFORMATIONS DU PRODUIT
# ------------------------------------------------------------

history = st.session_state["history"]

if not history.empty:

    st.divider()

    st.header("📦 Informations du produit")

    # Afficher le dernier produit récupéré
    last_product = history.iloc[-1]

    st.subheader(last_product["Title"])

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Prix du produit",
            last_product["Price"]
        )

    with col2:
        st.metric(
            "Date de collecte",
            str(last_product["Date"])
        )

    st.divider()

    # --------------------------------------------------------
    # 6. HISTORIQUE DES PRIX
    # --------------------------------------------------------

    st.header("📊 Historique des collectes")

    st.dataframe(
        history,
        use_container_width=True
    )

    # Nombre de collectes
    st.metric(
        "Nombre total de collectes",
        len(history)
    )

    # --------------------------------------------------------
    # 7. GRAPHIQUE DE SUIVI DES PRIX
    # --------------------------------------------------------

    st.subheader("📈 Évolution des prix")

    # Convertir les prix en nombres pour créer le graphique
    # Exemple : 19,99 € devient 19.99
    chart_data = history.copy()

    chart_data["NumericPrice"] = (
        chart_data["Price"]
        .astype(str)
        .str.replace(",", ".", regex=False)
        .str.replace(r"[^\d.]", "", regex=True)
    )

    chart_data["NumericPrice"] = pd.to_numeric(
        chart_data["NumericPrice"],
        errors="coerce"
    )

    if chart_data["NumericPrice"].notna().any():

        st.line_chart(
            chart_data.set_index("Date")["NumericPrice"]
        )

    else:
        st.info("Aucune donnée numérique disponible pour le graphique.")

    # --------------------------------------------------------
    # 8. TÉLÉCHARGER L'HISTORIQUE EN CSV
    # --------------------------------------------------------

    st.divider()

    st.header("⬇️ Télécharger les résultats")

    csv = history.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        label="Télécharger l'historique CSV",
        data=csv,
        file_name="AmazonWebScraperDataset.csv",
        mime="text/csv"
    )

    # Bouton pour effacer l'historique
    if st.button("Effacer l'historique"):

        st.session_state["history"] = pd.DataFrame(
            columns=["Title", "Price", "Date", "URL"]
        )

        st.rerun()

else:

    st.info(
        "Aucun produit récupéré pour le moment. "
        "Entrez une URL Amazon pour commencer."
    )