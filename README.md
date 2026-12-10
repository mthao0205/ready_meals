# Midi Check — composer son déjeuner avec des plats préparés

> Projet de Master 1 — *Programming Python for Data & AI*
> Données : Open Food Facts, catégorie **Ready Meals** (plats préparés)

*Contains data from Open Food Facts, available under the Open Database License.*

**Application en ligne :** `[lien à ajouter après le déploiement]`

![Capture de l'application](docs/capture_app.png) <!-- à ajouter : utile si l'appli est en veille -->

---

## 1. Le persona

**John, 20 ans, étudiant.** Il enchaîne cours et job étudiant et ne sait pas cuisiner : il déjeune de plats préparés.

| | |
|---|---|
| **Sa situation** | À 12 h 15, il a 30 minutes pour déjeuner. Il choisit un plat au rayon ou au micro-ondes de la fac. |
| **Son objectif** | Tenir un objectif pour son déjeuner : 650 kcal, 75 g de glucides, 30 g de protéines. |
| **Ce qui le gêne** | Les étiquettes sont données « pour 100 g », alors que le paquet pèse 320 g ou 550 g. Le calcul à la main prend du temps. |
| **La décision** | Choisir un ou deux plats, et le poids qu'il en mange, pour que son déjeuner reste dans ses objectifs. |
| **La victoire** | En moins d'une minute, il voit ce qu'il lui reste à couvrir ou ce qu'il dépasse. |

## 2. Ce que fait l'application

John cherche ses plats, indique le poids consommé, et l'application calcule ses apports (énergie, glucides, protéines) :

```
apport = valeur pour 100 g × poids consommé (g) / 100
écart  = objectif − total      (positif : reste à couvrir, négatif : dépassé)
```

`[Section à compléter : logique finale de l'application et sa preuve chiffrée.]`

## 3. Les données

- **Source :** extrait Open Food Facts de décembre 2026, catégorie Ready Meals : 50 000 produits.
- **Fichier de départ :** `ready_meals_final.csv` (50 000 lignes, 13 colonnes).
- **Fichier utilisé par l'application :** `ready_meals_cleaned.csv` (**46 580 produits, 9 colonnes**), produit par `data_cleaning.py`.
- Les données sont saisies par des bénévoles : elles contiennent des valeurs manquantes, impossibles et des doublons.

Colonnes du catalogue : `code`, `product_name`, `brands`, `quantity`, `allergens_tags`, `energy_kcal_100g`, `saturated_fat_100g`, `carbohydrates_100g`, `proteins_100g`.

### Règles de nettoyage (chiffrées)

Le script `data_cleaning.py` et le notebook `02_data_cleaning.ipynb` appliquent ces règles dans cet ordre :

| Étape | Règle | Action | Produits |
|---|---|---|---|
| 1 | Nom, code, énergie, glucides ou protéines manquant ou illisible | ligne supprimée | 3 237 |
| 2 | Valeurs nutritionnelles impossibles (voir ci-dessous) | ligne supprimée | 111 |
| 3 | Graisses saturées incohérentes | valeur vidée, produit gardé | 50 |
| 4 | Fibres : colonne retirée (33,9 % de valeurs manquantes) | colonne supprimée | — |
| 5 | Colonnes facultatives à plus de 50 % de vides (`serving_size`, `nutrition_data_per`, `data_quality_errors_tags`) | colonnes supprimées | — |
| 6 | Lignes identiques sur toutes les colonnes exportées | doublon supprimé | 72 |

Les contrôles de l'étape 2 (une ligne peut en enfreindre plusieurs) :

| Contrôle | Lignes signalées |
|---|---|
| Glucides ou protéines au-dessus de 100 g pour 100 g | 5 |
| Glucides + protéines supérieurs à 101 g pour 100 g | 12 |
| Énergie inférieure au minimum des protéines (4 kcal/g) de plus de 10 kcal | 59 |
| Énergie supérieure à 900 kcal pour 100 g | 13 |
| Énergie supérieure au maximum calculé de plus de 10 kcal | 51 |
| Énergie > 900 kcal avec alerte d'unité kJ/kcal | 1 |

Les unités simples sont harmonisées : par exemple `1L` devient `1000 ml`.

**Bilan :** 50 000 → **46 580** produits (93,16 % conservés, 3 420 supprimés). Contrôles finaux : 0 valeur obligatoire manquante, 0 doublon, 0 incohérence nutritionnelle.

### Limites connues

- **Les codes-barres sont abîmés.** Dans `ready_meals_final.csv`, 88 % des codes sont en notation scientifique (`3,17E+12`), probablement après une ouverture dans un tableur. Il n'y a que 6 144 codes distincts pour 46 580 lignes : l'application identifie donc un produit par son **ID de ligne**, pas par son code-barres.
- **Certains caractères sont perdus** dans les noms (`Fasola bia?a`, emojis remplacés par `??`).
- **Seules quatre valeurs nutritionnelles sont disponibles :** énergie, glucides, protéines et graisses saturées. Il n'y a pas de Nutri-Score, de NOVA, de sucres ni de sel.
- **Ne jamais ouvrir ni réenregistrer les CSV dans Excel** : c'est ce qui abîme les codes-barres.
- Une case vide veut dire « on ne sait pas », pas « zéro ».

### Piste de correction (non utilisée par l'application)

`build_dataset.py` reconstruit le catalogue à partir du CSV d'origine d'Open Food Facts (56 colonnes) en réutilisant les règles de `data_cleaning.py`. Il produit `ready_meals_cleaned_v2.csv` (46 676 produits, 20 colonnes, codes-barres intacts, avec Nutri-Score, NOVA, sucres, sel) et `cleaning_report_v2.csv` (une ligne par règle). Ces fichiers sont gardés comme amélioration possible du projet.

## 4. Organisation du dépôt

| Fichier | Rôle |
|---|---|
| `01_data_analysis.ipynb` | Exploration : valeurs manquantes, doublons, distributions, incohérences |
| `02_data_cleaning.ipynb` | Nettoyage étape par étape, avec le bilan chiffré |
| `03_application_logic.ipynb` | Logique de calcul du repas et 20 tests |
| `data_cleaning.py` | Règles de nettoyage et contrôles nutritionnels |
| `app.py` | Application Streamlit |
| `ready_meals_final.csv` | Fichier de départ du nettoyage (13 colonnes) |
| `ready_meals_cleaned.csv` | Catalogue nettoyé utilisé par l'application |
| `build_dataset.py`, `ready_meals_cleaned_v2.csv`, `cleaning_report_v2.csv` | Piste de correction (voir ci-dessus) |
| `requirements.txt` | Bibliothèques Python nécessaires |

## 5. Installer et lancer

```bash
pip install -r requirements.txt
streamlit run app.py
```

`app.py` doit se trouver dans le même dossier que `ready_meals_cleaned.csv`.

## 6. Preuve que ça marche

- Le calcul du repas est vérifié par **20 tests** (`03_application_logic.ipynb`) : recherche, poids, saisies invalides, ajout, modification, suppression, objectifs atteints ou dépassés.
- Le nettoyage est reproductible : le notebook 02 recalcule le CSV et le compare au fichier exporté (résultat identique).
- `[À compléter : vérification sur 20 cas faits à la main — combien de réponses ont du sens ?]`

## 7. Charte d'utilisation de l'IA

`[À rédiger par l'équipe : pour quelles tâches l'IA a été utilisée, celles que nous avons préféré faire sans elle (le choix du persona et de l'idée), et comment nous avons vérifié ses résultats (recomptage des chiffres avec un autre outil, exécution des tests).]`

## 8. Équipe

`[Noms des trois membres et rôles]`
