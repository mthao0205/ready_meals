# Règles métier de Midi Check

## 1. Objectif et besoins

Midi Check aide John, un étudiant pressé, à composer son déjeuner avec des plats préparés. Il choisit les produits, indique le poids mangé et voit ce qu’il lui reste à couvrir ou ce qu’il dépasse. [Présentation du projet](README.md)

| Mesure suivie | Colonne du catalogue | Objectif initial modifiable |
| --- | --- | ---: |
| Énergie (kcal) | `energy_kcal_100g` | 650 kcal |
| Glucides (g) | `carbohydrates_100g` | 75 g |
| Protéines (g) | `proteins_100g` | 30 g |

Chaque objectif est un nombre fini, positif ou nul. Le catalogue fournit les graisses saturées à titre facultatif. Les lipides totaux nécessiteraient une colonne dédiée.

## 2. Nettoyage des données

Le catalogue nettoyé conserve **46 580 fiches sur 50 000 (93,16 %)**. Le script lit `ready_meals_final.csv` et exporte `ready_meals_cleaned.csv` pour l’application.

| Étape | Règle | Résultat observé |
| --- | --- | --- |
| Préparer | Harmoniser les noms de colonnes, convertir les mesures nutritionnelles en nombres, garder les codes-barres en texte et retirer la colonne des fibres. | 50 000 lignes avant filtrage |
| Vérifier les champs essentiels | Écarter une ligne si le nom, le code-barres, l’énergie, les glucides ou les protéines sont manquants ou illisibles. Les nombres infinis sont traités comme manquants. | 3 237 lignes retirées |
| Contrôler les apports | Harmoniser les mesures simples en g ou ml, puis appliquer les limites nutritionnelles ci-dessous. | 111 lignes retirées |
| Traiter les champs facultatifs | Laisser les valeurs inconnues vides. Vider les mesures de graisses saturées incohérentes et retirer les colonnes facultatives à **plus de 50 % de valeurs manquantes** après filtrage. | 50 mesures vidées. Taille de portion, base de déclaration et alertes qualité retirées. |
| Supprimer les doublons | Comparer les lignes sur toutes les colonnes conservées. | 72 lignes retirées |

### Quand écarter une fiche pour incohérence ?

| Cas | Motif d’exclusion |
| --- | --- |
| Toute fiche | Valeur obligatoire négative, ou énergie inférieure de plus de 10 kcal à `4 × protéines (g)`. |
| Valeurs rapportées à 100 g | Glucides ou protéines au-dessus de 100 g, leur somme au-dessus de 101 g, ou énergie au-dessus de 900 kcal. Écarter aussi les valeurs qui dépassent le plafond calculé de plus de 10 kcal. Ce plafond compte 4 kcal/g pour les glucides et les protéines, puis 9 kcal/g pour la masse restante. |
| Base inconnue | Plus de 900 kcal avec une alerte signalant une inversion entre kJ et kcal ou une valeur en kcal supérieure à celle en kJ. |

La déclaration nutritionnelle, le poids du paquet ou celui de la portion permettent d’identifier la base de 100 g en l’absence d’indication de volume. Les graphiques aident à examiner les valeurs atypiques. Les valeurs plausibles sont conservées.

## 3. Fonctions de composition du repas

| Action | Règle |
| --- | --- |
| Rechercher un produit (`rechercher_produits`) | Chercher par nom complet ou partiel, avec ou sans majuscules. L’ID de ligne distingue les fiches qui partagent un nom ou un code-barres. |
| Proposer un poids (`proposer_poids`) | Proposer le poids du paquet lorsqu’il est indiqué clairement en g ou en kg. Le poids reste modifiable. Saisir le poids mangé en grammes si le poids manque ou est ambigu. |
| Valider le poids (`valider_quantite`) | Accepter un nombre fini supérieur à zéro, avec un point ou une virgule pour les décimales. |
| Ajouter ou modifier une portion (`definir_portion`) | Enregistrer un poids par fiche. Si le paquet indique un volume, confirmer que l’étiquette donne bien les apports pour 100 g avant de saisir le poids mangé. |
| Calculer le bilan (`calculer_repas`) | Appliquer `valeur pour 100 g × poids consommé en g / 100` à chaque produit, puis additionner les apports. Un repas vide donne des totaux de zéro. |
| Retirer un produit (`retirer_produit`) | Retirer la fiche et recalculer le repas. Réinitialiser le repas efface les produits sélectionnés et conserve les objectifs. |

Pour chaque mesure, l’écart vaut `objectif − total`. Un écart positif indique **Restant**, un écart nul **Atteint** et un écart négatif **Dépassé**. Le bilan s’actualise après un changement d’objectif ou de composition validé. 

## 4. Interface et lisibilité

- La section **Objectifs nutritionnels** permet de saisir les trois valeurs cibles.
- La section **Composition du repas** regroupe la recherche, la saisie des poids et les actions d’ajout, de modification, de retrait et de réinitialisation.
- La section **Bilan nutritionnel** affiche le total et l’objectif avec leurs unités, une barre plafonnée à 100 % et le détail par produit. Chaque état affiche un libellé et, si nécessaire, la quantité restante ou dépassée.

| Élément | Règle visuelle |
| --- | --- |
| Fond principal | Crème lumineux `#FBF8EE`, avec des panneaux clairs. |
| Couleur principale | Vert `#277047`. L’en-tête et les champs utilisent des verts pastel lumineux. |
| Texte | Noir `#000000` sur les surfaces claires, y compris pour les titres, les libellés, les champs et les chiffres lorsque le thème sombre est sélectionné. |
| Bilan | Barre verte `#78BA7D`. Indicateur bleu pour **Restant**, vert pour **Atteint** et orange pour **Dépassé**. |
| Mise en page | Composition et bilan côte à côte sur grand écran, empilés sur mobile. |

Les champs indiquent l’unité attendue. Une saisie invalide affiche un message près du formulaire et conserve le dernier poids valide.

L’application tient sur une page, conserve le repas pendant la session et affiche l’attribution Open Food Facts. [Application Streamlit](app.py) · [Configuration du thème](.streamlit/config.toml)
