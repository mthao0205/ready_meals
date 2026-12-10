from decimal import Decimal
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


DOSSIER = Path(__file__).resolve().parent
FICHIER_SOURCE = DOSSIER / "ready_meals_final.csv"
FICHIER_NETTOYE = DOSSIER / "ready_meals_cleaned.csv"
FICHIER_GRAPHIQUES = DOSSIER / "ready_meals_anomalies.png"

COLONNES_EN_GRAMMES = ["carbohydrates_100g", "proteins_100g"]
COLONNES_NUTRITION_OBLIGATOIRES = ["energy_kcal_100g", *COLONNES_EN_GRAMMES]
COLONNES_NUTRITION = [*COLONNES_NUTRITION_OBLIGATOIRES, "saturated_fat_100g"]
COLONNES_IDENTIFICATION = ["code", "product_name"]
COLONNES_OBLIGATOIRES = COLONNES_IDENTIFICATION + COLONNES_NUTRITION_OBLIGATOIRES
SEUIL_COLONNE_MANQUANTE = 0.50
UNITES_MASSE = r"(?i)\d\s*(?:mg|kg|gr?|grams?|oz|lbs?)\b"
UNITES_VOLUME = r"(?i)\d\s*(?:ml|cl|dl|l|fl\s*oz)\b"


def convertir_mesure(mesure):
    """Convertit une mesure simple en grammes ou en millilitres."""
    nombre = Decimal(mesure[1].replace(",", "."))
    unite = mesure[2].lower()
    facteurs = {"kg": 1000, "mg": Decimal("0.001"), "l": 1000, "dl": 100, "cl": 10}
    nombre *= facteurs.get(unite, 1)
    unite_standard = "ml" if unite in ("l", "dl", "cl", "ml") else "g"
    return f"{nombre.normalize():f} {unite_standard}"


def reperer_anomalies(donnees):
    """Renvoie les contrôles obligatoires et les incohérences des graisses saturées."""
    energie = donnees["energy_kcal_100g"]
    proteines = donnees["proteins_100g"]
    glucides = donnees["carbohydrates_100g"]

    # Open Food Facts normalise déjà les champs _100g pour 100 g ou 100 ml.
    # La quantité et la portion peuvent renseigner la base quand elle manque.
    base = donnees["nutrition_data_per"]
    mesure_en_masse = donnees["serving_size"].str.contains(UNITES_MASSE, na=False)
    mesure_en_masse |= donnees["quantity"].str.contains(UNITES_MASSE, na=False)
    indice_de_volume = donnees["serving_size"].str.contains(UNITES_VOLUME, na=False)
    indice_de_volume |= donnees["quantity"].str.contains(UNITES_VOLUME, na=False)
    base_en_volume = base.eq("100ml").fillna(False) | indice_de_volume
    base_en_grammes = base.eq("100g").fillna(False) | mesure_en_masse
    base_en_grammes &= ~base_en_volume

    # Les protéines apportent environ 4 kcal/g (annexe XIV du règlement UE
    # 1169/2011). Les glucides peuvent inclure des polyols peu énergétiques.
    energie_minimale = 4 * proteines
    # Pour le maximum, on suppose que toute la masse restante vaut 9 kcal/g.
    energie_maximale = 4 * (proteines + glucides) + 9 * (100 - proteines - glucides)
    marge_kcal = 10
    marge_grammes = 1

    controles = pd.DataFrame(index=donnees.index)
    controles["Valeur obligatoire négative"] = (
        donnees[COLONNES_NUTRITION_OBLIGATOIRES].lt(0).any(axis=1)
    )
    controles["Glucides ou protéines au-dessus de 100 g pour 100 g"] = (
        base_en_grammes & donnees[COLONNES_EN_GRAMMES].gt(100).any(axis=1)
    )
    controles["Somme glucides et protéines supérieure à 101 g pour 100 g"] = (
        base_en_grammes & donnees[COLONNES_EN_GRAMMES].sum(axis=1).gt(100 + marge_grammes)
    )
    controles["Énergie sous le minimum des protéines de plus de 10 kcal"] = energie.lt(
        energie_minimale - marge_kcal
    )
    controles["Énergie supérieure à 900 kcal pour 100 g"] = base_en_grammes & energie.gt(900)
    controles["Énergie au-dessus du maximum calculé de plus de 10 kcal"] = (
        base_en_grammes & energie.gt(energie_maximale + marge_kcal)
    )
    alerte_sur_unite = donnees["data_quality_errors_tags"].str.contains(
        r"kcal-(?:greater-than-in-kj|and-kj-are-reversed)", na=False
    )
    controles["Énergie supérieure à 900 kcal avec alerte sur l'unité kJ/kcal"] = (
        ~base_en_grammes & ~base_en_volume & energie.gt(900) & alerte_sur_unite
    )

    # En cas d'incohérence liée aux graisses saturées, on écarte seulement
    # cette mesure facultative. Le CSV ne permet pas de vérifier les lipides totaux.
    satures = donnees["saturated_fat_100g"]
    satures_incoherents = (
        satures.lt(0)
        | (base_en_grammes & satures.gt(100))
        | (base_en_grammes & (proteines + glucides + satures).gt(100 + marge_grammes))
        | energie.lt(energie_minimale + 9 * satures - marge_kcal)
    )
    return controles, satures_incoherents


def main():
    # 1. Lire le fichier et examiner les données brutes.
    donnees = pd.read_csv(FICHIER_SOURCE, sep=";", encoding="utf-8-sig", dtype={"code": "string"})
    lignes_initiales, nombre_colonnes = donnees.shape
    print("\n1. Analyse initiale")
    print(donnees.head().to_string(index=False))
    print(f"Dimensions initiales : {lignes_initiales} lignes, {nombre_colonnes} colonnes.")
    print("\nTypes à la lecture\n", donnees.dtypes.to_string())

    donnees = donnees.replace(r"^\s*$", pd.NA, regex=True)
    manquants = donnees.isna().sum()
    bilan_manquants = pd.DataFrame({
        "Nombre": manquants,
        "Pourcentage": (100 * manquants / lignes_initiales).round(2),
    })
    print("\nValeurs manquantes par colonne\n", bilan_manquants.to_string())

    doublons_initiaux = donnees.duplicated()
    print(f"Doublons de ligne avant nettoyage : {doublons_initiaux.sum()}.")
    if doublons_initiaux.any():
        print(donnees.loc[doublons_initiaux, COLONNES_IDENTIFICATION].head().to_string(index=False))

    donnees.columns = donnees.columns.str.strip().str.lower().str.replace(
        r"[-\s]+", "_", regex=True
    )
    # Convertir les nombres, y compris les décimales écrites avec une virgule.
    # Une valeur illisible ou infinie est inutilisable et devient manquante.
    for colonne in [*COLONNES_NUTRITION, "fiber_100g"]:
        valeurs = donnees[colonne].astype("string").str.strip().str.replace(",", ".", regex=False)
        nombres = pd.to_numeric(valeurs, errors="coerce").astype("float64")
        donnees[colonne] = nombres.replace([float("inf"), float("-inf")], float("nan"))

    statistiques_avant = donnees[[*COLONNES_NUTRITION, "fiber_100g"]].describe()
    print("\nStatistiques descriptives initiales\n", statistiques_avant.round(2).to_string())

    # 2. Retirer les fibres et exiger les cinq champs nécessaires.
    donnees = donnees.drop(columns="fiber_100g").dropna(subset=COLONNES_OBLIGATOIRES).copy()
    lignes_incompletes = lignes_initiales - len(donnees)
    print("\n2. Traitement des valeurs manquantes")
    print(f"{lignes_incompletes} lignes supprimées pour champ obligatoire manquant ou illisible. "
          f"{len(donnees)} lignes restantes après retrait de fiber_100g.")

    # 3. Harmoniser les textes et les mesures explicites avant de comparer les lignes.
    for colonne in donnees.select_dtypes(exclude="number").columns:
        donnees[colonne] = donnees[colonne].astype("string").str.strip()
        if colonne != "code":
            donnees[colonne] = donnees[colonne].str.replace(r"\s+", " ", regex=True)

    donnees["nutrition_data_per"] = (
        donnees["nutrition_data_per"].str.lower().str.replace(" ", "", regex=False)
    )
    mesure_simple = r"(?i)^(\d+(?:[.,]\d+)?)\s*(mg|kg|gr?|grams?|ml|cl|dl|l)$"
    for colonne in ["quantity", "serving_size"]:
        # Les descriptions composées restent textuelles (ex. « 1 portion (250 g) »).
        donnees[colonne] = donnees[colonne].str.replace(
            mesure_simple, convertir_mesure, regex=True
        )

    # 4. Examiner les distributions avant d'appliquer les règles nutritionnelles.
    print("\n3. Noms des colonnes, textes et unités des mesures simples harmonisés.")
    print("\n4. Analyse des anomalies sur les lignes avec champs obligatoires complets")
    etiquettes = {
        "energy_kcal_100g": "Énergie (kcal)",
        "saturated_fat_100g": "Graisses saturées (g)",
        "carbohydrates_100g": "Glucides (g)",
        "proteins_100g": "Protéines (g)",
    }
    figure, axes = plt.subplots(4, 2, figsize=(10, 11), layout="constrained")
    figure.suptitle("Nutrition pour 100 g ou 100 ml avant le retrait des anomalies")
    axes[0, 0].set_title("Boîtes à moustaches (échelle symétrique logarithmique)")
    axes[0, 1].set_title("Histogrammes (jusqu'au 99e percentile)")

    for indice, colonne in enumerate(COLONNES_NUTRITION):
        valeurs = donnees[colonne].dropna()
        quartile_1 = valeurs.quantile(0.25)
        quartile_3 = valeurs.quantile(0.75)
        ecart_interquartile = quartile_3 - quartile_1
        atypiques = (valeurs < quartile_1 - 1.5 * ecart_interquartile) | (
            valeurs > quartile_3 + 1.5 * ecart_interquartile
        )
        print(f"{etiquettes[colonne]} : {atypiques.sum()} valeurs hors des moustaches.")

        boite, histogramme = axes[indice]
        boite.boxplot(valeurs)
        boite.set_xticks([])
        boite.set_ylabel(etiquettes[colonne])
        boite.set_yscale("symlog", linthresh=1)
        histogramme.hist(valeurs[valeurs <= valeurs.quantile(0.99)], bins=25)
        histogramme.set_xlabel(etiquettes[colonne])
        histogramme.set_ylabel("Nombre de produits")

    figure.savefig(FICHIER_GRAPHIQUES, dpi=150)
    plt.close(figure)

    controles, satures_incoherents = reperer_anomalies(donnees)
    anomalies_confirmees = controles.any(axis=1)
    print("\nLes moustaches servent au repérage. Les règles ci-dessous décident du retrait.")
    print("Marges de 1 g sur la somme des nutriments et de 10 kcal sur les calculs énergétiques.")
    print("\nLignes par critère (une ligne peut cumuler plusieurs critères)")
    print(controles.sum().to_string())
    print("\nExemples de lignes écartées")
    print(donnees.loc[anomalies_confirmees, COLONNES_IDENTIFICATION + COLONNES_NUTRITION]
          .head(25).to_string(index=False))
    donnees = donnees.loc[~anomalies_confirmees].copy()
    nombre_anomalies = int(anomalies_confirmees.sum())
    print(f"{nombre_anomalies} lignes supprimées pour incohérence dans les valeurs obligatoires.")
    satures_incoherents = satures_incoherents.loc[donnees.index]
    donnees.loc[satures_incoherents, "saturated_fat_100g"] = pd.NA
    print(f"{satures_incoherents.sum()} mesures de graisses saturées laissées vides "
          "pour incohérence, avec conservation du produit.")

    # 5. Retirer les colonnes facultatives trop vides, puis comparer les lignes exportées.
    print("\n5. Sélection des colonnes et validation finale")
    facultatives = donnees.columns.drop(COLONNES_OBLIGATOIRES)
    taux_manquants = donnees[facultatives].isna().mean()
    colonnes_ecartees = taux_manquants[taux_manquants > SEUIL_COLONNE_MANQUANTE]
    print(f"Colonnes facultatives à plus de {SEUIL_COLONNE_MANQUANTE:.0%} de vides")
    for colonne, taux in colonnes_ecartees.items():
        print(f"  {colonne} : {taux:.2%} de valeurs manquantes.")

    export = donnees.drop(columns=colonnes_ecartees.index).drop_duplicates()
    doublons_supprimes = len(donnees) - len(export)
    print(f"{doublons_supprimes} doublons de ligne supprimés sur les colonnes exportées.")

    # Les colonnes de contexte restent disponibles pour revérifier les lignes retenues.
    controles_finaux, satures_finaux = reperer_anomalies(donnees.loc[export.index])
    manquants_finaux = int(export[COLONNES_OBLIGATOIRES].isna().sum().sum())
    doublons_finaux = int(export.duplicated().sum())
    anomalies_finales = int(controles_finaux.any(axis=1).sum())
    if manquants_finaux or doublons_finaux or anomalies_finales or satures_finaux.any():
        raise ValueError("Échec des contrôles de validation. Export annulé.")

    print(f"Valeurs obligatoires manquantes : {manquants_finaux}. Doublons : {doublons_finaux}. "
          f"Lignes en échec aux règles nutritionnelles obligatoires : {anomalies_finales}.")
    # Les étiquettes du fournisseur signalent des cas à vérifier avec les données sources.
    alertes_source = donnees.loc[export.index, "data_quality_errors_tags"].str.contains(
        r"energy-value-in-(?:kcal|kj)|saturated-fat-greater-than-fat", na=False
    )
    print(f"{alertes_source.sum()} lignes exportées portent une alerte source sur l'énergie "
          "ou les graisses saturées à vérifier.")
    nutrition_exportee = [colonne for colonne in COLONNES_NUTRITION if colonne in export]
    statistiques_apres = export[nutrition_exportee].describe()
    comparaison = pd.concat({
        "Avant": statistiques_avant[nutrition_exportee].T,
        "Après": statistiques_apres.T,
    }, axis=1)
    print("\nStatistiques comparées\n", comparaison.round(2).to_string())

    lignes_conservees = len(export)
    lignes_supprimees = lignes_initiales - lignes_conservees
    print(f"Lignes conservées : {lignes_conservees} ({lignes_conservees / lignes_initiales:.2%}).")
    print(f"Lignes supprimées : {lignes_supprimees} ({lignes_supprimees / lignes_initiales:.2%}).")
    codes_scientifiques = export["code"].str.fullmatch(r"\d+(?:[.,]\d+)?[eE][+-]?\d+")
    print(f"{codes_scientifiques.sum()} codes sont déjà écrits en notation scientifique "
          "dans le CSV source. Ils sont conservés comme texte.")

    # 6. Écrire un nouveau CSV avec le séparateur du fichier source.
    export.to_csv(FICHIER_NETTOYE, sep=";", encoding="utf-8", index=False)
    print(f"\n6. Fichier exporté : {FICHIER_NETTOYE.name}")
    print(f"Graphiques enregistrés : {FICHIER_GRAPHIQUES.name}")


if __name__ == "__main__":
    main()
