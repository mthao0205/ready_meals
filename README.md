# Midi Check — Build your lunch from ready meals

> Master 1 project — *Programming Python for Data & AI*
>
> Data: Open Food Facts, **Ready Meals** category.

*Contains data from Open Food Facts, available under the Open Database License.*

**Live application:** https://readymeals-nvbzxvkzrvdaee8zhxzmsx.streamlit.app/ 
<img width="1920" height="1769" alt="image" src="https://github.com/user-attachments/assets/e39ab875-861c-401e-9244-9bd5b742a593" />

Presentation: https://docs.google.com/presentation/d/1tIp3oAcuMiD2J4rkFpHswjpRLF5IHbozsc7_fVUiFwU/edit?usp=sharing 

---

## 1. The persona

**John, 20, student.** He has a busy schedule and cannot cook. Lacking time and cooking skills, he mostly eats ready meals for lunch.

| | Description |
|---|---|
| **His situation** | At 12:15 pm, he has 30 minutes for lunch. |
| **His goal** | Quickly put together a lunch that fits his nutritional targets: 650 kcal, 75 g of carbohydrates and 30 g of protein. |
| **What gets in his way** | Faced with many ready meals, he does not know which ones to choose or how to combine them to meet his targets. |
| **The decision** | Choose the products and quantities that best match his nutritional needs before buying them. |
| **The win** | Put together his lunch quickly and make an informed decision without doing any manual calculations. |

## 2. What the application does

Midi Check is a food decision-support tool. It lets users build a lunch from ready meals according to personalised nutritional targets.

### Features

- Set the nutritional targets for lunch.
- Search among 46,580 products.
- Select several products and their quantities.
- Automatically calculate the nutritional intake.
- See the remaining amounts and any overshoot.
- Edit, remove or add products to adjust the meal.
- Reset the meal while keeping the targets.

### How it works

1. The user sets targets for calories, carbohydrates and protein.
2. They search for and select a product.
3. The application suggests the product's weight when it is available and valid.
4. If the weight is missing or ambiguous, the user enters the quantity in grams manually.
5. The application calculates the product's intake and adds it to the meal summary.
6. The total intake is compared with the nutritional targets.
7. The summary is updated after each confirmed change.

### Calculation formulas

```
Intake = value per 100 g × weight eaten (g) / 100

Total = sum of the intakes of the selected products

Gap = target − total
```

| Gap | Meaning |
|---|---|
| Positive | Amount remaining |
| Zero | Target reached |
| Negative | Target exceeded |

Quantities must be numeric, finite and strictly positive. Volumes are not automatically converted into weights.

### Worked example

Simulation run in the notebook `03_application_logic.ipynb` with real products from the catalogue:

| Product | Quantity | Calories | Carbohydrates | Protein |
|---|---:|---:|---:|---:|
| Vegetable meatballs | 150 g | 282 kcal | 11.4 g | 18.75 g |
| Crunchy quinoa | 100 g | 217 kcal | 22 g | 7.2 g |
| Salmon lasagne | 150 g | 280.5 kcal | 16.5 g | 12.3 g |
| **Total** | **400 g** | **779.5 kcal** | **49.9 g** | **38.25 g** |

Comparison with John's targets:

| Indicator | Target | Total | Result |
|---|---:|---:|---|
| Calories | 650 kcal | 779.5 kcal | 129.5 kcal over |
| Carbohydrates | 75 g | 49.9 g | 25.1 g remaining |
| Protein | 30 g | 38.25 g | 8.25 g over the target |

John can therefore adjust the products and their quantities before making his decision.

## 3. The data

- **Source:** Open Food Facts extract from December 2026, Ready Meals category.
- **Starting file:** `ready_meals_final.csv` — 50,000 rows, 13 columns.
- **Cleaned file:** `ready_meals_cleaned.csv` — 46,580 rows, 9 columns.
- The data is entered by volunteers and may contain missing values, inconsistencies and duplicates.

### Columns of the cleaned catalogue

| Column | Description |
|---|---|
| `code` | Barcode |
| `product_name` | Product name |
| `brands` | Brand |
| `quantity` | Package size |
| `allergens_tags` | Allergen information |
| `energy_kcal_100g` | Energy |
| `saturated_fat_100g` | Saturated fat |
| `carbohydrates_100g` | Carbohydrates |
| `proteins_100g` | Protein |

### Cleaning rules

The script `data_cleaning.py` and the notebook `02_data_cleaning.ipynb` apply the following rules:

| Step | Rule | Impact |
|---|---|---:|
| 1 | Remove fibre: 33.9% missing values | 1 column |
| 2 | Remove rows whose required fields are missing or unreadable | 3,237 products |
| 3 | Standardise texts, types and units | No removal |
| 4 | Remove nutritional anomalies | 111 products |
| 5 | Blank out inconsistent saturated fat values | 50 values |
| 6 | Remove optional columns with more than 50% missing values | 3 columns |
| 7 | Remove rows that are identical on the exported columns | 72 products |

The required fields are the name, barcode, calories, carbohydrates and protein.

Missing values in the three essential nutritional columns largely overlap. Removing those rows therefore guarantees that the data needed for the calculations is available while limiting the loss of products.

### Nutritional anomaly detection

| Check | Rows flagged |
|---|---:|
| Negative calories, protein or carbohydrates | 0 |
| Carbohydrates or protein > 100 g/100 g | 5 |
| Carbohydrates + protein > 101 g/100 g | 12 |
| Energy below the calculated minimum by more than 10 kcal | 59 |
| Energy > 900 kcal/100 g | 13 |
| Energy above the calculated maximum by more than 10 kcal | 51 |
| Energy > 900 kcal with a kJ/kcal alert and unknown basis | 1 |

A product can break several rules. In total, 111 distinct products are removed.

The energy checks rely on the following nutritional coefficients:

- Protein: 4 kcal/g.
- Standard carbohydrates: 4 kcal/g.
- Fat: 9 kcal/g.

```
Minimum energy = 4 × P

Maximum energy = 4 × (P + C) + 9 × (100 − P − C)
```

P stands for protein and C for carbohydrates.

A 10 kcal margin is applied to the calculated energy limits and a 1 g margin to the sum of nutrients.

The energy minimum only takes protein into account, because some carbohydrates, notably polyols, provide less than 4 kcal/g.

The weight-based checks and the maximum-energy check are applied to products identified as using a 100 g basis.

Histograms and boxplots help spot unusual values, but only the inconsistencies defined by the cleaning rules lead to a removal.

### Cleaning results

| Indicator | Before | After |
|---|---:|---:|
| Number of products | 50,000 | 46,580 |
| Number of columns | 13 | 9 |
| Maximum calories | 32,800 | 900 |
| Maximum carbohydrates | 373.33 g | 94 g |
| Maximum protein | 133.33 g | 95 g |
| Retention rate | 100% | 93.16% |

**Summary:**

- 46,580 products kept (93.16%).
- 3,420 products removed (6.84%).
- 0 missing required values.
- 0 duplicates on the exported columns.
- 0 inconsistencies detected by the final nutritional checks.

### Known limitations

- **Degraded barcodes:** about 88% of the barcodes in the starting file are in scientific notation, probably after the file was handled in a spreadsheet. The application therefore uses a row identifier to tell products apart.
- **Incorrect characters:** some product names contain badly encoded characters.
- **Limited nutritional data:** total fat, sugars, salt, Nutri-Score and NOVA score are not available in the file used.
- **Saturated fat:** available as an optional value, but not part of the application's nutritional targets. It does not represent total fat.
- **Missing quantities:** the user must enter the weight eaten when it is unknown.
- **Units:** values given per 100 ml need particular care. No automatic conversion between millilitres and grams is performed.
- **Missing values:** an unknown value is never treated as zero.
- **Scope:** the application compares intake with the targets set by the user. It does not prescribe a diet.

Avoid re-saving the CSV files in Excel without protecting the barcodes and the data formats.

## 4. Repository structure

| File | Role |
|---|---|
| `01_data_analysis.ipynb` | Data exploration and diagnosis |
| `02_data_cleaning.ipynb` | Cleaning, justification of the rules and figures |
| `03_application_logic.ipynb` | Business logic, simulation and validation of the calculations |
| `data_cleaning.py` | Implementation of the cleaning rules |
| `app.py` | Streamlit application |
| `ready_meals_final.csv` | Starting dataset (13 columns) |
| `ready_meals_cleaned.csv` | Cleaned dataset |
| `BUSINESS_RULES.md` | Documentation of the business rules |
| `AI_USAGE.md` | Documentation of AI usage |
| `.streamlit/config.toml` | Streamlit configuration |
| `requirements.txt` | Python dependencies |
| `README.md` | Project documentation |

### Technologies used

| Technology | Use |
|---|---|
| Python | Data processing and business logic |
| Pandas | Analysis, cleaning and calculations |
| Matplotlib | Visualisation of distributions and anomalies |
| Jupyter Notebook | Documentation and experimentation |
| Streamlit | Interactive web interface |
| GitHub | Code management and collaboration |

## 5. Install and run

### Clone the repository

```bash
git clone https://github.com/mthao0205/ready_meals.git
cd ready_meals
```

### Install the dependencies

```bash
pip install -r requirements.txt
```

### Start the application

```bash
streamlit run app.py
```

The application is available locally at http://localhost:8501.

The file `ready_meals_cleaned.csv` must be in the same folder as `app.py`.

### Reproduce the cleaning

```bash
python data_cleaning.py
```

The three notebooks can also be run to reproduce the analysis, the cleaning and the validation of the business logic.

## 6. Local deployment

The application is currently deployed **locally**: it runs on our own computers and is not hosted online yet. This is how we run it.

### Prerequisites

- Python 3 and `pip`.
- Git, to clone the repository.
- A web browser.

### Steps

1. **Clone the repository** and move into the folder (see section 5).
2. **Create an isolated environment** so the project does not interfere with other Python installations:

   ```bash
   python -m venv .venv
   ```

   Activate it:

   - Windows (PowerShell): `.venv\Scripts\Activate.ps1`
   - macOS / Linux: `source .venv/bin/activate`

3. **Install the dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

4. **Check that the data file is present.** `ready_meals_cleaned.csv` must sit next to `app.py`. Otherwise the application shows the message *"Placez ready_meals_cleaned.csv dans le même dossier que app.py."*
5. **Start the server:**

   ```bash
   streamlit run app.py
   ```

   Streamlit opens the browser automatically. If it does not, go to http://localhost:8501.
6. **Stop the server** with `Ctrl+C` in the terminal.

### Useful options

| Need | Command |
|---|---|
| Use another port (if 8501 is busy) | `streamlit run app.py --server.port 8600` |
| Start without opening the browser | `streamlit run app.py --server.headless true` |
| Check that the server is running | open http://localhost:8501/_stcore/health — it answers `ok` |

The look of the interface (light theme and colours) is set in `.streamlit/config.toml`; no other configuration is needed.

### What we checked

On a Windows 11 computer with Python 3.14, Streamlit 1.68.0 and pandas 3.1.2, the application started without errors. The home page displayed *"46 580 produits à rechercher par nom"*, the default targets (650 kcal, 75 g of carbohydrates, 30 g of protein) and an empty meal summary. The server health check answered `ok`.

`requirements.txt` pins Streamlit 1.53.1 and pandas 2.2.3. We did not test those exact versions on Python 3.14, and pandas 2.2.3 may have no ready-made package for that Python version. If the installation fails, use an older Python 3 version or install the latest `streamlit` and `pandas` instead.

### Next step: online deployment

The assignment recommends Streamlit Community Cloud, which deploys a GitHub repository for free. The live link will be added at the top of this README once it exists. Free hosting may put an inactive application to sleep, which is why the screenshot at the top is included.

## 7. Proof that it works

### Validation of the business logic

The notebook `03_application_logic.ipynb` contains 20 test cases. The expected results are computed separately from the catalogue's nutritional values.

| Test category | Tests passed |
|---|---:|
| Search and weight suggestion | 2/2 |
| Handling of missing quantities | 2/2 |
| Calculation of nutritional intake | 2/2 |
| Input validation | 8/8 |
| Empty meal, add, edit and remove | 4/4 |
| Targets reached and exceeded | 2/2 |
| **Total** | **20/20 (100%)** |

### Validation of the cleaning

The notebook `02_data_cleaning.ipynb` reproduces the cleaning and compares the result with the exported CSV.

The result is identical to the file `ready_meals_cleaned.csv`.

### Validation of the application

The application logic was also checked by reproducing the 20 tests and the 6 simulation steps of the notebook.

The checks notably cover:

- Searching for and selecting products.
- Adding, editing and removing products.
- Handling of missing quantities and invalid input.
- Updating of the nutritional summary.
- Readability of the interface on desktop and mobile.

The team completes these checks by re-reading the notebooks, doing manual calculations and testing directly in the application.

## 8. AI usage policy

### With AI

We used ChatGPT and Codex to:

- Optimise the Python code.
- Develop the analysis, cleaning and calculation notebooks.
- Develop the Streamlit application.

### Without AI

Business decisions remain the team's responsibility:

- Defining the persona and identifying their problem.
- Choosing the use case and the features.
- Selecting the relevant data.
- Selecting the cleaning rules and the business logic.

AI supports the implementation but does not decide the project's direction on its own.

### Our checks

- Re-reading the notebooks to understand and check the generated code.
- Analysing the statistics before and after cleaning.
- Manually checking the nutritional calculations.
- Running the test cases and comparing expected and obtained results.
- Testing the features directly in the application.

### Example of an error identified and corrected

Our first cleaning strategy systematically removed every row containing a missing value. It kept only 310 products out of 50,000, i.e. 0.62% of the dataset.

We reviewed this strategy by separating essential data from optional data.

Products whose essential nutritional information was complete were kept, even when some secondary information was missing.

This fix kept 46,580 products, i.e. 93.16% of the initial dataset, after all the cleaning checks.

**Principle:** use AI to speed up development, while keeping understanding, validation and responsibility for the results.

## 9. Team

Project carried out as part of the Master 1 course — *Programming Python for Data & AI*.
- NGUYEN Minh Thao
- AYARI Zeineb
- MANSOURI Ali

---

## Sources and documentation

- [Open Food Facts](https://world.openfoodfacts.org/)
- [Open Food Facts — Data](https://world.openfoodfacts.org/data)
- [Streamlit documentation](https://docs.streamlit.io/)
- [Pandas documentation](https://pandas.pydata.org/docs/)
- [Project GitHub repository](https://github.com/mthao0205/ready_meals)

*Contains data from Open Food Facts, available under the Open Database License.*
