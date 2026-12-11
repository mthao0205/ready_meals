# Midi Check — Composer son déjeuner avec des plats préparés

> Projet de Master 1 — *Programming Python for Data & AI*
>
> Données : Open Food Facts, catégorie **Ready Meals** (plats préparés).

*Contains data from Open Food Facts, available under the Open Database License.*

**Application en ligne :** [Lien à ajouter]
<img width="1920" height="1699" alt="image" src="https://github.com/user-attachments/assets/aa4e9f13-bd29-4940-8f69-b70d4a518adb" />

---

## 1. Le persona

**John, 20 ans, étudiant.** Il a un emploi du temps chargé et ne sait pas cuisiner. Par manque de temps et de compétences culinaires, il privilégie les plats préparés pour son déjeuner.

| | Description |
|---|---|
| **Sa situation** | À 12 h 15, il dispose de 30 minutes pour déjeuner. |
| **Son objectif** | Composer rapidement un déjeuner adapté à ses objectifs nutritionnels : 650 kcal, 75 g de glucides et 30 g de protéines. |
| **Ce qui le gêne** | Face à de nombreux plats préparés, il ne sait pas lesquels choisir ni comment les associer pour respecter ses objectifs. |
| **La décision** | Choisir les produits et les quantités qui correspondent le mieux à ses besoins nutritionnels avant de les acheter. |
| **La victoire** | Composer rapidement son déjeuner et prendre une décision éclairée sans effectuer de calculs manuels. |

## 2. Ce que fait l'application

Midi Check est un outil d'aide à la décision alimentaire permettant de composer un déjeuner à partir de plats préparés, en fonction d'objectifs nutritionnels personnalisés.

### Fonctionnalités

- Définir les objectifs nutritionnels du déjeuner.
- Rechercher des produits parmi 46 580 références.
- Sélectionner plusieurs produits et leurs quantités.
- Calculer automatiquement les apports nutritionnels.
- Visualiser les quantités restantes et les dépassements.
- Modifier, supprimer ou ajouter des produits pour ajuster le repas.
- Réinitialiser le repas tout en conservant les objectifs.

### Logique de fonctionnement

1. L'utilisateur définit ses objectifs en calories, glucides et protéines.
2. Il recherche et sélectionne un produit.
3. L'application propose le poids du produit lorsqu'il est disponible et valide.
4. Si le poids est manquant ou ambigu, l'utilisateur saisit manuellement la quantité en grammes.
5. L'application calcule les apports du produit et les ajoute au bilan du repas.
6. Les apports totaux sont comparés aux objectifs nutritionnels.
7. Le bilan est actualisé après chaque modification validée.

### Formules de calcul

```
Apport = valeur pour 100 g × poids consommé (g) / 100

Total = somme des apports des produits sélectionnés

Écart = objectif − total
```

| Écart | Interprétation |
|---|---|
| Positif | Quantité restante |
| Nul | Objectif atteint |
| Négatif | Objectif dépassé |

Les quantités consommées doivent être numériques, finies et strictement positives. Les volumes ne sont pas automatiquement convertis en poids.

### Exemple concret

Simulation réalisée dans le notebook `03_application_logic.ipynb` avec des produits réels du catalogue :

| Produit | Quantité | Calories | Glucides | Protéines |
|---|---:|---:|---:|---:|
| Boulettes aux légumes | 150 g | 282 kcal | 11,4 g | 18,75 g |
| Quinoa croquant | 100 g | 217 kcal | 22 g | 7,2 g |
| Lasagnes au saumon | 150 g | 280,5 kcal | 16,5 g | 12,3 g |
| **Total** | **400 g** | **779,5 kcal** | **49,9 g** | **38,25 g** |

Comparaison avec les objectifs de John :

| Indicateur | Objectif | Total | Bilan |
|---|---:|---:|---|
| Calories | 650 kcal | 779,5 kcal | 129,5 kcal dépassées |
| Glucides | 75 g | 49,9 g | 25,1 g restants |
| Protéines | 30 g | 38,25 g | 8,25 g au-dessus de l'objectif |

John peut ainsi ajuster les produits et leurs quantités avant de prendre sa décision.

## 3. Les données

- **Source :** extrait Open Food Facts de décembre 2026, catégorie Ready Meals.
- **Fichier initial :** `ready_meals_final.csv` — 50 000 lignes, 13 colonnes.
- **Fichier nettoyé :** `ready_meals_cleaned.csv` — 46 580 lignes, 9 colonnes.
- Les données sont saisies par des bénévoles et peuvent contenir des valeurs manquantes, des incohérences et des doublons.

### Colonnes du catalogue nettoyé

| Colonne | Description |
|---|---|
| `code` | Code-barres |
| `product_name` | Nom du produit |
| `brands` | Marque |
| `quantity` | Conditionnement |
| `allergens_tags` | Informations sur les allergènes |
| `energy_kcal_100g` | Énergie |
| `saturated_fat_100g` | Graisses saturées |
| `carbohydrates_100g` | Glucides |
| `proteins_100g` | Protéines |

### Règles de nettoyage

Le script `data_cleaning.py` et le notebook `02_data_cleaning.ipynb` appliquent les règles suivantes :

| Étape | Règle | Impact |
|---|---|---:|
| 1 | Suppression des fibres : 33,9 % de valeurs manquantes | 1 colonne |
| 2 | Suppression des lignes dont les champs obligatoires sont manquants ou illisibles | 3 237 produits |
| 3 | Standardisation des textes, types et unités | Aucune suppression |
| 4 | Suppression des anomalies nutritionnelles | 111 produits |
| 5 | Mise à vide des graisses saturées incohérentes | 50 valeurs |
| 6 | Suppression des colonnes facultatives contenant plus de 50 % de valeurs manquantes | 3 colonnes |
| 7 | Suppression des lignes identiques sur les colonnes exportées | 72 produits |

Les champs obligatoires sont le nom, le code-barres, les calories, les glucides et les protéines.

Les valeurs manquantes dans les trois colonnes nutritionnelles essentielles se recoupent largement. Les supprimer permet donc de garantir la disponibilité des données nécessaires aux calculs tout en limitant la perte de produits.

### Détection des anomalies nutritionnelles

| Contrôle | Lignes signalées |
|---|---:|
| Calories, protéines ou glucides négatifs | 0 |
| Glucides ou protéines > 100 g/100 g | 5 |
| Glucides + protéines > 101 g/100 g | 12 |
| Énergie inférieure au minimum calculé de plus de 10 kcal | 59 |
| Énergie > 900 kcal/100 g | 13 |
| Énergie supérieure au maximum calculé de plus de 10 kcal | 51 |
| Énergie > 900 kcal avec alerte kJ/kcal et base inconnue | 1 |

Un produit peut enfreindre plusieurs règles. Au total, 111 produits distincts sont supprimés.

Les contrôles énergétiques reposent sur les coefficients nutritionnels suivants :

- Protéines : 4 kcal/g.
- Glucides standards : 4 kcal/g.
- Lipides : 9 kcal/g.

```
Énergie minimale = 4 × P

Énergie maximale = 4 × (P + G) + 9 × (100 − P − G)
```

P représente les protéines et G les glucides.

Une marge de 10 kcal est appliquée aux limites énergétiques calculées et une marge de 1 g à la somme des nutriments.

Le minimum énergétique ne prend en compte que les protéines, car certains glucides, notamment les polyols, peuvent apporter moins de 4 kcal/g.

Les contrôles liés à la masse et au maximum énergétique sont appliqués aux produits identifiés sur une base de 100 g.

Les histogrammes et boxplots permettent de repérer les valeurs atypiques, mais seules les incohérences définies par les règles de nettoyage entraînent une suppression.

### Résultats du nettoyage

| Indicateur | Avant | Après |
|---|---:|---:|
| Nombre de produits | 50 000 | 46 580 |
| Nombre de colonnes | 13 | 9 |
| Calories maximales | 32 800 | 900 |
| Glucides maximums | 373,33 g | 94 g |
| Protéines maximales | 133,33 g | 95 g |
| Taux de conservation | 100 % | 93,16 % |

**Bilan :**

- 46 580 produits conservés (93,16 %).
- 3 420 produits supprimés (6,84 %).
- 0 valeur obligatoire manquante.
- 0 doublon sur les colonnes exportées.
- 0 incohérence détectée par les contrôles nutritionnels finaux.

### Limites connues

- **Codes-barres dégradés :** environ 88 % des codes du fichier initial sont en notation scientifique, probablement à la suite d'une manipulation dans un tableur. L'application utilise donc un identifiant de ligne pour distinguer les produits.
- **Caractères incorrects :** certains noms de produits contiennent des caractères mal encodés.
- **Données nutritionnelles limitées :** les lipides totaux, les sucres, le sel, le Nutri-Score et le score NOVA ne sont pas disponibles dans le fichier utilisé.
- **Graisses saturées :** disponibles à titre facultatif, mais non intégrées aux objectifs nutritionnels de l'application. Elles ne représentent pas les lipides totaux.
- **Quantités manquantes :** l'utilisateur doit renseigner le poids consommé lorsque celui-ci est inconnu.
- **Unités :** les valeurs exprimées pour 100 ml nécessitent une vigilance particulière. Aucune conversion automatique entre millilitres et grammes n'est effectuée.
- **Valeurs manquantes :** une donnée inconnue n'est jamais assimilée à zéro.
- **Périmètre :** l'application compare les apports aux objectifs définis par l'utilisateur. Elle ne prescrit pas de régime alimentaire.

Éviter de réenregistrer les fichiers CSV dans Excel sans protéger les codes-barres et les formats de données.

## 4. Organisation du dépôt

| Fichier | Rôle |
|---|---|
| `01_data_analysis.ipynb` | Exploration et diagnostic des données |
| `02_data_cleaning.ipynb` | Nettoyage, justification des règles et bilan chiffré |
| `03_application_logic.ipynb` | Logique métier, simulation et validation des calculs |
| `data_cleaning.py` | Implémentation des règles de nettoyage |
| `app.py` | Application Streamlit |
| `ready_meals_final.csv` | Dataset original |
| `ready_meals_cleaned.csv` | Dataset nettoyé |
| `BUSINESS_RULES.md` | Documentation des règles métier |
| `AI_USAGE.md` | Documentation de l'utilisation de l'IA |
| `.streamlit/config.toml` | Configuration de Streamlit |
| `requirements.txt` | Dépendances Python |
| `README.md` | Documentation du projet |

### Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python | Traitement des données et logique métier |
| Pandas | Analyse, nettoyage et calculs |
| Matplotlib | Visualisation des distributions et anomalies |
| Jupyter Notebook | Documentation et expérimentation |
| Streamlit | Interface web interactive |
| GitHub | Gestion du code et collaboration |

## 5. Installer et lancer

### Cloner le dépôt

```bash
git clone https://github.com/mthao0205/ready_meals.git
cd ready_meals
```

### Installer les dépendances

```bash
pip install -r requirements.txt
```

### Démarrer l'application

```bash
streamlit run app.py
```

L'application est accessible localement sur http://localhost:8501.

Le fichier `ready_meals_cleaned.csv` doit se trouver dans le même dossier que `app.py`.

### Reproduire le nettoyage

```bash
python data_cleaning.py
```

Les trois notebooks peuvent également être exécutés pour reproduire l'analyse, le nettoyage et la validation de la logique métier.

## 6. Preuve que ça marche

### Validation de la logique métier

Le notebook `03_application_logic.ipynb` contient 20 cas de test. Les résultats attendus sont calculés séparément à partir des valeurs nutritionnelles du catalogue.

| Catégorie de test | Tests réussis |
|---|---:|
| Recherche et proposition du poids | 2/2 |
| Gestion des quantités manquantes | 2/2 |
| Calcul des apports nutritionnels | 2/2 |
| Validation des saisies | 8/8 |
| Repas vide, ajout, modification et suppression | 4/4 |
| Objectifs atteints et dépassés | 2/2 |
| **Total** | **20/20 (100 %)** |

### Validation du nettoyage

Le notebook `02_data_cleaning.ipynb` reproduit le nettoyage et compare le résultat au CSV exporté.

Le résultat obtenu est identique au fichier `ready_meals_cleaned.csv`.

### Validation de l'application

La logique de l'application a également été vérifiée en reproduisant les 20 tests et les 6 étapes de simulation du notebook.

Les vérifications portent notamment sur :

- La recherche et la sélection des produits.
- L'ajout, la modification et la suppression des produits.
- La gestion des quantités manquantes et des saisies invalides.
- L'actualisation du bilan nutritionnel.
- La lisibilité de l'interface sur ordinateur et mobile.

L'équipe complète ces vérifications par la relecture des notebooks, des calculs manuels et des tests directement sur l'application.

## 7. Charte d'utilisation de l'IA

### Avec l'IA

Nous avons utilisé ChatGPT et Codex pour :

- Optimiser le code Python.
- Développer les notebooks d'analyse, de nettoyage et de calcul.
- Développer l'application Streamlit.

### Sans l'IA

Les décisions métier restent sous la responsabilité de l'équipe :

- Définition du persona et identification de son problème.
- Choix du cas d'usage et des fonctionnalités.
- Sélection des données pertinentes.
- Sélection des règles de nettoyage et de la logique métier.

L'IA accompagne l'implémentation, mais ne décide pas seule des orientations du projet.

### Nos vérifications

- Relecture des notebooks pour comprendre et contrôler le code généré.
- Analyse des statistiques avant et après nettoyage.
- Vérification manuelle des calculs nutritionnels.
- Exécution des cas de test et comparaison des résultats attendus et obtenus.
- Tests des fonctionnalités directement sur l'application.

### Exemple d'erreur identifiée et corrigée

La première stratégie de nettoyage supprimait systématiquement toutes les lignes contenant des valeurs manquantes. Elle ne conservait que 310 produits sur 50 000, soit 0,62 % du dataset.

Nous avons revu cette stratégie en distinguant les données essentielles des données facultatives.

Les produits dont les informations nutritionnelles indispensables étaient complètes ont été conservés, même lorsque certaines informations secondaires étaient absentes.

Cette correction a permis de conserver 46 580 produits, soit 93,16 % du dataset initial, après l'ensemble des contrôles de nettoyage.

**Principe :** utiliser l'IA pour accélérer le développement, tout en conservant la compréhension, la validation et la responsabilité des résultats.

## 8. Équipe

Projet réalisé dans le cadre du Master 1 — *Programming Python for Data & AI*.
- NGUYEN Minh Thao
- AYARI Zeineb
- MANSOURI Ali

---

## Sources et documentation

- [Open Food Facts](https://world.openfoodfacts.org/)
- [Open Food Facts — Données](https://world.openfoodfacts.org/data)
- [Documentation Streamlit](https://docs.streamlit.io/)
- [Documentation Pandas](https://pandas.pydata.org/docs/)
- [Dépôt GitHub du projet](https://github.com/mthao0205/ready_meals)

*Contains data from Open Food Facts, available under the Open Database License.*
