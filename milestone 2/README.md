# Milestone 2 · Google Play Store

**Exploratory Data Analysis and Feature Engineering**  
USN **4SF25CI184** · Section **3B**

## [Open the Jupyter notebook with code and outputs for Tasks 1–5](Milestone_2.ipynb)

Read the saved results directly on GitHub, or open the notebook in Jupyter to run it one cell at a time. All code is in the notebook. The `google-play` folder holds the data, charts and supporting files.

[Original CSV](google-play/googleplaystore.csv) · [Processed CSV](google-play/googleplaystore_processed.csv) · [14 findings and feature definitions](google-play/README.md) · [Statistical report](google-play/analysis_report.txt)

## What does a five-star rating tell us about an app’s reach?

Of 271 titles with a perfect score, **215 had fewer than ten reviews**. In this historical [Google Play Store dataset](https://github.com/krishnaik06/playstore-Dataset), the rank correlation between reviews and install levels is 0.968. The correlation between stars and install levels is only 0.027. A useful comparison should show the review count beside the star rating.

![Review counts and install thresholds with the correlation heatmap](google-play/03_relationships.png)

## Find the code by task

The cell numbers below match the saved execution order in [Milestone_2.ipynb](Milestone_2.ipynb). Each task builds on the preceding cells.

| Task | Code cells | What the output shows |
| --- | ---: | --- |
| 1 · Dataset selection and understanding | 1–2 | Five sample records, 10,841 rows, 13 columns, column names, data types and memory usage |
| 2 · Data quality and cleaning | 3–12 | Missing values, exact duplicates, incorrect entries, data conversions, title selection, IQR outliers and the cleaned table |
| 3 · Exploratory data analysis | 13–26 | Statistics, 10 plots and 14 observations about ratings, installs, prices, sizes and updates |
| 4 · Feature engineering | 27–33 | Calculations and checks for 13 new features, including ranges, data types and missing counts |
| 5 · Final analysis and documentation | 34–36 | Final shape of 9,659 rows and 26 columns, CSV export, reload checks, results and limitations |

### Examples from the notebook

These short extracts help locate the main steps. Run the full notebook in order to define all variables.

**Task 1** reads the CSV and displays the first five records.

```python
raw = pd.read_csv(folder / "googleplaystore.csv")
raw.head()
```

**Task 2** removes exact copies and shows rows whose rating is outside the 1–5 scale.

```python
df = raw.drop_duplicates().copy()
invalid = (df["Rating"] < 1) | (df["Rating"] > 5)
df[invalid]
```

**Task 3** compares the median install levels of free and paid titles.

```python
print(df.groupby("type")["installs_floor"].median())
```

**Task 4** creates two features from the update date.

```python
final = df.copy()
final["update_year"] = df["last_updated"].dt.year
final["days_since_update"] = (reference_date - df["last_updated"]).dt.days
```

**Task 5** exports the processed table and checks the number of rows and columns.

```python
output = folder / "googleplaystore_processed.csv"
final.to_csv(output, index=False)
saved = pd.read_csv(output)
assert saved.shape == final.shape
```

## Run the notebook

1. Download or clone the repository. Keep `Milestone_2.ipynb` and the `google-play` folder together.
2. With Python 3.12 installed, open a terminal in the `milestone 2` folder and run the commands below.
3. In Jupyter, select **Restart Kernel and Run All Cells**. The last code cell prints **Report saved. All checks passed.**

```bash
python -m pip install -r google-play/requirements.txt
python -m notebook Milestone_2.ipynb
```

The notebook reads the original CSV and recreates five two-panel PNG figures, the text report and the processed CSV. Running it again replaces only these generated files. The original CSV remains unchanged.

## Conclusion

The minimum install threshold and the number of reviews describe audience size more directly than average stars do. The new features support comparisons within categories and show how missing ratings affect smaller apps. The latest recorded update is from 8 August 2018. The data describe a historical snapshot and cannot establish whether changes in pricing or update frequency caused more installs.
