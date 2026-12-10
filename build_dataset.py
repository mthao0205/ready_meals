"""Reconstruit le catalogue à partir du CSV Open Food Facts d'origine (56 colonnes).

Pourquoi ce script ?
    ready_meals_final.csv avait été réenregistré dans un tableur : 88 % des
    codes-barres y sont en notation scientifique (ex. « 3,17E+12 »). Ce script
    repart du fichier d'origine, lit `code` comme du texte et réutilise les
    règles de nettoyage de data_cleaning.py (sans les réécrire).

Utilisation :
    python build_dataset.py --source chemin/vers/ready_meals.csv

Sorties (les anciens fichiers ne sont pas modifiés) :
    ready_meals_cleaned_v2.csv   le catalogue nettoyé
    cleaning_report_v2.csv       une ligne par règle : combien de produits, pourquoi
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

from data_cleaning import COLONNES_OBLIGATOIRES, convertir_mesure, reperer_anomalies

DOSSIER = Path(__file__).resolve().parent
FICHIER_NETTOYE = DOSSIER / "ready_meals_cleaned_v2.csv"
FICHIER_RAPPORT = DOSSIER / "cleaning_report_v2.csv"

# Colonnes de l'original dont on a besoin (sur 56).
COLONNES_SOURCE = [
    "code", "product_name", "brands", "quantity", "serving_size", "nutrition_data_per",
    "nutriscore_grade", "nova_group", "additives_n",
    "energy-kcal_100g", "fat_100g", "saturated-fat_100g", "carbohydrates_100g",
    "sugars_100g", "fiber_100g", "proteins_100g", "salt_100g",
    "allergens_tags", "data_quality_errors_tags",
]
NUTRIMENTS = [
    "energy_kcal_100g", "fat_100g", "saturated_fat_100g", "carbohydrates_100g",
    "sugars_100g", "fiber_100g", "proteins_100g", "salt_100g",
]
COLONNES_NUMERIQUES = [*NUTRIMENTS, "nova_group", "additives_n"]
COLONNES_EXPORT = [
    "code", "product_name", "brands", "quantity", "quantity_g", "serving_size", "serving_g",
    "is_liquid", "nutriscore_grade", "nova_group", "additives_n", "allergens_tags", *NUTRIMENTS,
]

rapport = []


def noter(etape, regle, action, nombre, pourquoi):
    """Affiche une règle et la garde pour le rapport chiffré."""
    nombre = int(nombre)
    rapport.append({"etape": etape, "regle": regle, "action": action,
                    "produits_concernes": nombre, "pourquoi": pourquoi})
    print(f"  [{etape}] {regle} : {nombre} ({action})")


def main():
    parseur = argparse.ArgumentParser()
    parseur.add_argument("--source", required=True, type=Path, help="ready_meals.csv d'origine")
    arguments = parseur.parse_args()

    # 1. Lecture : le code-barres est lu comme TEXTE (sinon les zéros de tête disparaissent).
    donnees = pd.read_csv(arguments.source, usecols=COLONNES_SOURCE,
                          dtype={"code": "string"}, low_memory=False)
    initial = len(donnees)
    print(f"1. Lecture : {initial} lignes, {donnees.shape[1]} colonnes utiles sur 56.")
    donnees.columns = donnees.columns.str.strip().str.lower().str.replace(r"[-\s]+", "_", regex=True)
    donnees = donnees.replace(r"^\s*$", pd.NA, regex=True)

    # Les nombres illisibles ou infinis deviennent manquants (même règle que data_cleaning.py).
    for colonne in COLONNES_NUMERIQUES:
        valeurs = pd.to_numeric(donnees[colonne], errors="coerce").astype("float64")
        donnees[colonne] = valeurs.replace([float("inf"), float("-inf")], float("nan"))

    # Harmoniser les textes et les mesures simples (« 1L » -> « 1000 ml »).
    for colonne in donnees.select_dtypes(exclude="number").columns:
        donnees[colonne] = donnees[colonne].astype("string").str.strip()
        if colonne != "code":
            donnees[colonne] = donnees[colonne].str.replace(r"\s+", " ", regex=True)
    donnees["nutrition_data_per"] = donnees["nutrition_data_per"].str.lower().str.replace(" ", "", regex=False)
    mesure_simple = r"(?i)^(\d+(?:[.,]\d+)?)\s*(mg|kg|gr?|grams?|ml|cl|dl|l)$"
    for colonne in ["quantity", "serving_size"]:
        donnees[colonne] = donnees[colonne].str.replace(mesure_simple, convertir_mesure, regex=True)

    print("\n2. Règles de nettoyage")
    # R1. Champs obligatoires manquants -> ligne supprimée.
    manquants = donnees[COLONNES_OBLIGATOIRES].isna()
    for colonne in COLONNES_OBLIGATOIRES:
        print(f"      champ {colonne} vide : {int(manquants[colonne].sum())}")
    incomplet = manquants.any(axis=1)
    noter("R1", "Champ obligatoire manquant (code, nom, kcal, glucides, protéines)",
          "ligne supprimée", incomplet.sum(),
          "Sans ces 5 champs, on ne peut ni identifier le produit ni calculer l'apport du repas.")
    donnees = donnees.loc[~incomplet].copy()

    # R2. Incohérences nutritionnelles obligatoires (règles de data_cleaning.py).
    controles, satures_incoherents = reperer_anomalies(donnees)
    anomalies = controles.any(axis=1)
    for critere, nombre in controles.sum().items():
        print(f"      {critere} : {int(nombre)}")
    noter("R2", "Valeurs nutritionnelles impossibles (7 contrôles de data_cleaning.py)",
          "ligne supprimée", anomalies.sum(),
          "Ex. 32 800 kcal/100 g ou glucides + protéines > 101 g : erreurs de saisie ou d'unité.")
    donnees = donnees.loc[~anomalies].copy()
    satures_incoherents = satures_incoherents.loc[donnees.index]
    donnees.loc[satures_incoherents, "saturated_fat_100g"] = pd.NA
    noter("R3", "Graisses saturées incohérentes", "valeur vidée, produit gardé",
          satures_incoherents.sum(), "Mesure facultative : on la retire sans perdre le produit.")

    # R4. Colonnes facultatives nouvelles (absentes de l'ancien CSV) : bornes physiques.
    for colonne in ["fat_100g", "sugars_100g", "fiber_100g", "salt_100g"]:
        invalide = donnees[colonne].lt(0) | donnees[colonne].gt(100)
        noter("R4", f"{colonne} négatif ou > 100 g pour 100 g", "valeur vidée, produit gardé",
              invalide.sum(), "Impossible physiquement : au plus 100 g de nutriment dans 100 g.")
        donnees.loc[invalide, colonne] = pd.NA
    sucres_trop_hauts = donnees["sugars_100g"].gt(donnees["carbohydrates_100g"] + 1)
    noter("R5", "Sucres > glucides (+1 g de marge)", "valeur vidée, produit gardé",
          sucres_trop_hauts.sum(), "Les sucres sont une partie des glucides : ils ne peuvent pas les dépasser.")
    donnees.loc[sucres_trop_hauts, "sugars_100g"] = pd.NA
    satures_sup_gras = donnees["saturated_fat_100g"].gt(donnees["fat_100g"] + 1)
    noter("R6", "Graisses saturées > lipides totaux (+1 g de marge)", "valeur saturées vidée, produit gardé",
          satures_sup_gras.sum(), "Les saturés sont une partie des lipides. On peut enfin le vérifier : le CSV de départ n'avait pas les lipides.")
    donnees.loc[satures_sup_gras, "saturated_fat_100g"] = pd.NA
    total_macros = (donnees[["fat_100g", "carbohydrates_100g", "proteins_100g"]].sum(axis=1, min_count=3)
                    + donnees["fiber_100g"].fillna(0))
    macros_trop_hautes = total_macros.gt(101)
    noter("R7", "Lipides + glucides + protéines + fibres > 101 g pour 100 g", "valeur lipides vidée, produit gardé",
          macros_trop_hautes.sum(), "Plus de 100 g de nutriments dans 100 g est impossible ; le gras est le champ facultatif.")
    donnees.loc[macros_trop_hautes, "fat_100g"] = pd.NA

    # R8. Scores : on ne garde que des valeurs valides.
    grade_valide = donnees["nutriscore_grade"].str.lower().isin(list("abcde"))
    noter("R8", "Nutri-Score 'unknown' ou 'not-applicable'", "valeur vidée, produit gardé",
          (~grade_valide & donnees["nutriscore_grade"].notna()).sum(),
          "Ce ne sont pas des notes : « on ne sait pas », pas une catégorie.")
    donnees["nutriscore_grade"] = donnees["nutriscore_grade"].str.lower().where(grade_valide, pd.NA)
    nova_valide = donnees["nova_group"].isin([1, 2, 3, 4])
    donnees["nova_group"] = donnees["nova_group"].where(nova_valide).astype("Int64")
    donnees["additives_n"] = donnees["additives_n"].astype("Int64")

    # R9. Arrondir à 0,1 (3 797 valeurs avaient jusqu'à 6 décimales dans l'ancien CSV).
    avant = donnees[NUTRIMENTS].copy()
    donnees[NUTRIMENTS] = donnees[NUTRIMENTS].round(1)
    noter("R9", "Valeurs nutritionnelles arrondies à 0,1", "valeur arrondie (cellules)",
          (avant.ne(donnees[NUTRIMENTS]) & avant.notna()).sum().sum(),
          "Des valeurs comme 38.499302 viennent d'un calcul par portion : précision inutile et trompeuse.")

    # R10. Poids exploitables et liquides (pour le calcul de l'appli).
    poids_paquet = donnees["quantity"].str.extract(r"^(\d+(?:\.\d+)?) g$")[0].astype("float64")
    poids_portion = donnees["serving_size"].str.extract(r"(\d+(?:[.,]\d+)?)\s*g\b", flags=re.I)[0]
    poids_portion = poids_portion.str.replace(",", ".", regex=False).astype("float64")
    donnees["quantity_g"] = poids_paquet
    donnees["serving_g"] = poids_portion
    donnees["is_liquid"] = (
        donnees["quantity"].str.endswith(" ml", na=False) | donnees["nutrition_data_per"].eq("100ml").fillna(False)
    )
    noter("R10", "Liquide (quantité en ml ou valeurs pour 100 ml)", "colonne is_liquid = True",
          donnees["is_liquid"].sum(), "Les valeurs sont par 100 ml, pas par 100 g : l'appli ne doit pas les traiter comme des grammes.")
    noter("R10", "Produit sans poids de paquet exploitable en g", "quantity_g vide",
          donnees["quantity_g"].isna().sum(), "L'utilisateur devra saisir le poids lui-même.")

    # R11. Doublons : sur le vrai code-barres, chaque produit est unique.
    doublons_code = donnees.duplicated(subset="code")
    noter("R11", "Doublon de code-barres", "ligne supprimée", doublons_code.sum(),
          "Le même code-barres ne peut désigner qu'un produit.")
    donnees = donnees.loc[~doublons_code].copy()
    cle = ["product_name", "brands", "quantity", "energy_kcal_100g", "carbohydrates_100g", "proteins_100g"]
    noter("INFO", "Même nom, marque, quantité et nutriments mais code différent", "gardés (aucune action)",
          donnees.duplicated(subset=cle).sum(), "Codes différents : produits différents pour Open Food Facts.")

    # 3. Contrôles finaux.
    print("\n3. Contrôles finaux")
    controles_finaux, satures_finaux = reperer_anomalies(donnees)
    # Un code abîmé par un tableur ressemble à « 3,17E+12 » : il contient autre chose que des chiffres.
    codes_en_chiffres = donnees["code"].str.fullmatch(r"\d+")
    longueur_inhabituelle = ~donnees["code"].str.fullmatch(r"\d{8,14}") & codes_en_chiffres
    print(f"  (info) {int(longueur_inhabituelle.sum())} codes de plus de 14 chiffres : "
          "codes internes de magasins, conservés tels quels.")
    resultats = {
        "valeurs obligatoires manquantes": int(donnees[COLONNES_OBLIGATOIRES].isna().sum().sum()),
        "codes en double": int(donnees["code"].duplicated().sum()),
        "codes qui ne sont pas uniquement des chiffres": int((~codes_en_chiffres).sum()),
        "lignes en échec aux règles obligatoires": int(controles_finaux.any(axis=1).sum()),
        "graisses saturées incohérentes": int(satures_finaux.sum()),
    }
    for nom, nombre in resultats.items():
        print(f"  {nom} : {nombre}")
    if any(resultats.values()):
        sys.exit("Échec des contrôles finaux : export annulé.")

    export = donnees[COLONNES_EXPORT]
    print("\n  Taux de valeurs manquantes (colonnes facultatives) :")
    print((100 * export.isna().mean()).round(1).to_string())
    export.to_csv(FICHIER_NETTOYE, sep=";", encoding="utf-8", index=False)
    pd.DataFrame(rapport).to_csv(FICHIER_RAPPORT, sep=";", encoding="utf-8", index=False)
    print(f"\nLignes : {initial} -> {len(export)} ({len(export) / initial:.2%} conservées)")
    print(f"Écrit : {FICHIER_NETTOYE.name}, {FICHIER_RAPPORT.name}")


if __name__ == "__main__":
    main()
