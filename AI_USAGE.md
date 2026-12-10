# Utilisation de Codex dans le projet Ready Meals

## Répartition du travail

J’ai fourni le jeu de données et défini le besoin métier, les règles de nettoyage et le fonctionnement attendu de l’application. J’ai formulé les demandes à Codex et les ai ajustées en fonction des résultats. Codex a proposé des choix techniques, écrit le code et exécuté les vérifications décrites ci-dessous.

## Échanges et décisions

J’ai échangé avec Codex sur les règles de nettoyage, les objectifs nutritionnels et le fonctionnement de l’application. L’idée principale était de garder les produits dont les données essentielles étaient complètes, même lorsque des champs facultatifs étaient vides, pour composer un déjeuner et comparer ses apports aux objectifs.

## Vérifications effectuées

Codex a vérifié le fichier exporté, reproduit les 20 tests et les 6 étapes de simulation du notebook avec la logique de l’application, puis testé les interactions Streamlit. Le contraste de l’interface finale a été contrôlé sur ordinateur et mobile avec un thème sombre forcé. [Notebook de logique métier](03_application_logic.ipynb) · [Application Streamlit](app.py)

