import re
from math import isfinite
from pathlib import Path

import pandas as pd
import streamlit as st


FICHIER_CATALOGUE = Path(__file__).with_name("ready_meals_cleaned.csv")
NUTRIMENTS = {
    "energy_kcal_100g": "Énergie (kcal)",
    "carbohydrates_100g": "Glucides (g)",
    "proteins_100g": "Protéines (g)",
}
OBJECTIFS_INITIAUX = {
    "Énergie (kcal)": 650.0,
    "Glucides (g)": 75.0,
    "Protéines (g)": 30.0,
}
UNITES = ("kcal", "g", "g")
CONDITIONNEMENT_VOLUME = re.compile(r"\d\s*(?:ml|cl|dl|l|fl\.?\s*oz)\b", re.I)

STYLE = """
<style>
[data-testid="stAppViewContainer"] {
    background-image: linear-gradient(180deg, #5c956914, transparent 34rem);
}
[data-testid="stMainBlockContainer"] {
    max-width: 77rem;
    padding: 3.5rem clamp(1rem, 3vw, 2.5rem) 2rem;
}
.st-key-entete {
    padding: clamp(1.25rem, 4vw, 3rem);
    border-radius: 1.5rem;
    background: radial-gradient(ellipse at 100% -30%, #5d8a52, transparent 68%),
                linear-gradient(112deg, #173e35, #24533d);
}
.st-key-entete h1 {
    color: #f5faeb;
    font-size: clamp(2rem, 5vw, 3.45rem);
    letter-spacing: -.045em;
    padding: 0;
}
.st-key-entete [data-testid="stCaptionContainer"] p { color: #dfeddc; }
.st-key-objectifs, .st-key-composition, .st-key-bilan { padding: .45rem; }
.st-key-objectifs h2, .st-key-composition h2, .st-key-bilan h2 {
    font-size: clamp(1.3rem, 2.5vw, 1.65rem);
    letter-spacing: -.025em;
}
.st-key-composition [data-testid="stBaseButton-primaryFormSubmit"] {
    color: #fff;
    background: #285d46;
    border-color: #285d46;
}
.st-key-composition [data-testid="stBaseButton-primaryFormSubmit"]:hover {
    color: #fff;
    background: #204d39;
}
.st-key-bilan [role="progressbar"] > div > div { background-color: #4b8a64; }
@media (max-width: 860px) {
    .st-key-espace-repas [data-testid="stHorizontalBlock"]:has(.st-key-composition):has(.st-key-bilan) {
        flex-direction: column;
    }
    .st-key-espace-repas [data-testid="stHorizontalBlock"]:has(.st-key-composition):has(.st-key-bilan) > [data-testid="stColumn"] {
        width: 100%;
        flex: 1 1 auto;
    }
}
</style>
"""


@st.cache_data(show_spinner=False)
def charger_catalogue(chemin):
    catalogue = pd.read_csv(chemin, sep=";", dtype={"code": "string"})
    catalogue.index.name = "ID produit"
    return catalogue


# Calculs et règles de saisie repris de 03_application_logic.ipynb.
def proposer_poids(conditionnement):
    poids = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*(kg|g)\s*", str(conditionnement), re.I)
    if poids is None:
        return None

    grammes = float(poids[1].replace(",", "."))
    if poids[2].lower() == "kg":
        grammes *= 1000
    return grammes if isfinite(grammes) and grammes > 0 else None


def rechercher_produits(catalogue, nom, limite=8):
    nom = nom.strip()
    if not nom:
        raise ValueError("Saisir tout ou partie du nom d’un produit.")

    correspondances = catalogue["product_name"].str.contains(
        nom, case=False, regex=False, na=False
    )
    resultats = catalogue.loc[correspondances, ["product_name", "brands", "quantity"]].head(limite).copy()
    resultats["Poids proposé (g)"] = resultats["quantity"].map(proposer_poids)
    return resultats


def valider_quantite(saisie):
    message = "Saisir un nombre fini strictement positif en grammes."
    try:
        grammes = float(str(saisie).strip().replace(",", "."))
    except ValueError:
        raise ValueError(message) from None
    if not isfinite(grammes) or grammes <= 0:
        raise ValueError(message)
    return grammes


def calculer_repas(catalogue, repas, objectifs):
    quantites = pd.Series(repas, dtype="float64", name="Quantité (g)")
    produits = catalogue.loc[quantites.index]
    apports = produits[list(NUTRIMENTS)].mul(quantites / 100, axis=0).rename(columns=NUTRIMENTS)
    detail = produits[["product_name"]].rename(columns={"product_name": "Produit"})
    detail = detail.join(quantites).join(apports)

    totaux = apports.sum()
    if not totaux.map(isfinite).all():
        raise ValueError("Les quantités sont trop grandes pour calculer des totaux finis.")

    ecarts = objectifs - totaux
    ecarts = ecarts.mask(ecarts.abs() < 1e-10, 0.0)
    etats = pd.Series("Atteint", index=ecarts.index)
    etats.loc[ecarts > 0] = "Restant"
    etats.loc[ecarts < 0] = "Dépassé"
    bilan = pd.DataFrame({"Objectif": objectifs, "Total": totaux, "Écart": ecarts, "État": etats})
    return detail, bilan


def definir_portion(catalogue, repas, id_produit, objectifs, quantite_g=None, *,
                    reference_100g_confirmee=False):
    if id_produit not in catalogue.index:
        raise ValueError("Choisir un ID produit affiché dans les résultats.")
    conditionnement = catalogue.at[id_produit, "quantity"]

    if CONDITIONNEMENT_VOLUME.search(str(conditionnement)) and not reference_100g_confirmee:
        raise ValueError("Le conditionnement est en volume. Vérifier la référence pour 100 g avant la saisie.")

    if quantite_g is None:
        quantite_g = proposer_poids(conditionnement)
    if quantite_g is None:
        raise ValueError("Saisir le poids consommé en grammes pour ce produit.")

    grammes = valider_quantite(quantite_g)
    repas_modifie = repas.copy()
    repas_modifie[id_produit] = grammes
    resultat = calculer_repas(catalogue, repas_modifie, objectifs)
    repas[id_produit] = grammes
    return resultat


def retirer_produit(catalogue, repas, id_produit, objectifs):
    if id_produit not in repas:
        raise ValueError("Ce produit ne figure pas dans le déjeuner.")
    del repas[id_produit]
    return calculer_repas(catalogue, repas, objectifs)


def formater_nombre(valeur):
    if valeur and (abs(valeur) < 0.01 or abs(valeur) >= 1e7):
        return f"{valeur:.4g}".replace(".", ",")
    return f"{valeur:,.2f}".rstrip("0").rstrip(".").replace(",", "\u202f").replace(".", ",")


def saisir_objectifs():
    with st.container(border=True, key="objectifs"):
        st.header("Objectifs nutritionnels")
        colonnes = st.columns(3)
        valeurs = {
            nom: colonne.number_input(nom, value=defaut, min_value=0.0, step=1.0, key=f"objectif_{indice}")
            for indice, ((nom, defaut), colonne) in enumerate(zip(OBJECTIFS_INITIAUX.items(), colonnes))
        }
        objectifs = pd.Series(valeurs, dtype="float64", name="Objectif")
        if not objectifs.map(isfinite).all():
            st.error("Saisissez un objectif numérique pour chaque nutriment.")
            st.stop()
    return objectifs


def ajouter_depuis_catalogue(catalogue, repas, objectifs):
    recherche = st.text_input("Rechercher par nom", placeholder="Ex. ratatouille", key="recherche")
    if not recherche.strip():
        return
    resultats = rechercher_produits(catalogue, recherche, limite=50)
    if resultats.empty:
        st.info("Aucun produit trouvé pour ce nom.")
        return

    # Le numéro distingue les fiches qui partagent un nom et un conditionnement.
    libelles = {
        indice: " · ".join([ligne["product_name"], *ligne[["brands", "quantity"]].dropna(), f"#{indice}"])
        for indice, ligne in resultats.iterrows()
    }
    id_produit = st.selectbox(
        "Produit", list(resultats.index), index=None, format_func=libelles.get,
        placeholder="Choisir un résultat", key="produit_choisi",
    )
    if len(resultats) == 50:
        st.caption("50 résultats affichés. Précisez le nom pour cibler votre recherche.")
    if id_produit is None:
        return
    if id_produit in repas:
        st.info("Ce produit est déjà dans le repas. Sa quantité se modifie dans la liste ci-dessous.")
        return

    produit = resultats.loc[id_produit]
    poids = proposer_poids(produit["quantity"])
    volume = CONDITIONNEMENT_VOLUME.search(str(produit["quantity"]))
    etiquette = "Poids proposé (g)" if poids is not None else "Poids consommé (g)"
    with st.form(f"ajout_{id_produit}", border=False):
        saisie = st.text_input(
            etiquette, value="" if poids is None else str(poids).replace(".", ","),
            placeholder="Ex. 150", key=f"quantite_ajout_{id_produit}",
            help="Vérifiez que les valeurs de l’étiquette sont données pour 100 g.",
        )
        reference_confirmee = False
        if volume:
            reference_confirmee = st.checkbox(
                "L’étiquette indique les valeurs nutritionnelles pour 100 g."
            )
        ajouter = st.form_submit_button("Ajouter au repas", type="primary", width="stretch")
        if ajouter:
            try:
                quantite = None if poids is None and not saisie.strip() else saisie
                definir_portion(
                    catalogue, repas, id_produit, objectifs, quantite,
                    reference_100g_confirmee=reference_confirmee,
                )
            except ValueError as erreur:
                st.error(str(erreur))
            else:
                st.rerun()


def afficher_produits_du_repas(catalogue, repas, objectifs):
    st.subheader("Produits du repas")
    if not repas:
        st.caption("Recherchez un produit pour composer votre déjeuner.")
        return

    for id_produit, poids in repas.items():
        nom = catalogue.at[id_produit, "product_name"]
        with st.expander(f"{nom} · {formater_nombre(poids)} g"):
            with st.form(f"edition_{id_produit}", border=False):
                saisie = st.text_input(
                    "Quantité (g)", value=str(poids).replace(".", ","), key=f"quantite_edition_{id_produit}"
                )
                edition, suppression = st.columns(2)
                enregistrer = edition.form_submit_button("Enregistrer", type="primary", width="stretch")
                retirer = suppression.form_submit_button("Retirer", width="stretch")
                if retirer:
                    retirer_produit(catalogue, repas, id_produit, objectifs)
                    st.rerun()
                if enregistrer:
                    try:
                        # Une base de 100 g a déjà été confirmée à l’ajout pour les volumes.
                        definir_portion(
                            catalogue, repas, id_produit, objectifs, saisie,
                            reference_100g_confirmee=True,
                        )
                    except ValueError as erreur:
                        st.error(str(erreur))
                    else:
                        st.rerun()

    st.button("Réinitialiser le repas", on_click=repas.clear, key="reinitialiser")


def afficher_bilan(catalogue, repas, objectifs):
    with st.container(border=True, key="bilan"):
        st.header("Bilan nutritionnel")
        detail, bilan = calculer_repas(catalogue, repas, objectifs)
        for indice, (nutriment, ligne) in enumerate(bilan.iterrows()):
            unite = UNITES[indice]
            objectif, total, ecart, etat = ligne[["Objectif", "Total", "Écart", "État"]]
            if indice:
                st.divider()
            st.metric(nutriment, formater_nombre(total))
            progression = float(total / objectif) if total < objectif else 1.0
            st.progress(progression, text=f"Objectif · {formater_nombre(objectif)} {unite}")
            if etat == "Atteint":
                st.badge(etat, color="green")
            else:
                couleur = "blue" if etat == "Restant" else "orange"
                st.badge(f"{etat} · {formater_nombre(abs(ecart))} {unite}", color=couleur)

        if repas:
            with st.expander("Détail des apports par produit"):
                st.dataframe(detail.round(2), hide_index=True, width="stretch")


def main():
    st.set_page_config(page_title="Mon déjeuner", page_icon="🥗", layout="wide")
    st.html(STYLE)
    try:
        catalogue = charger_catalogue(FICHIER_CATALOGUE)
    except FileNotFoundError:
        st.error("Placez ready_meals_cleaned.csv dans le même dossier que app.py.")
        st.stop()

    repas = st.session_state.setdefault("repas", {})
    with st.container(key="entete"):
        st.title("Composez votre déjeuner")
        st.caption(f"{len(catalogue):,} produits à rechercher par nom".replace(",", " "))

    objectifs = saisir_objectifs()
    with st.container(key="espace-repas"):
        composition, bilan = st.columns([1.45, 1], gap="medium")
        with composition, st.container(border=True, key="composition"):
            st.header("Composition du repas")
            ajouter_depuis_catalogue(catalogue, repas, objectifs)
            afficher_produits_du_repas(catalogue, repas, objectifs)
        with bilan:
            afficher_bilan(catalogue, repas, objectifs)

    st.caption("Contains data from Open Food Facts, available under the Open Database License")


if __name__ == "__main__":
    main()
