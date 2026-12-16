# Milestone 2 | Google Play Store

**Exploratory Data Analysis and Feature Engineering**  
USN **4SF25CI184** · Section **3B**

[Open the complete analysis](google-play/README.md) · [View the Python script](google-play/analysis.py) · [Browse all project files](google-play/)

## What does a five-star rating tell us about an app’s reach?

Of the 271 titles with a perfect score, **215 had fewer than ten reviews**. This project uses a historical [Google Play Store dataset](https://github.com/krishnaik06/playstore-Dataset) to investigate how ratings, review counts, price and update recency relate to published install levels.

![Scatter plot and heatmap comparing reviews, ratings and install thresholds](google-play/03_relationships.png)

Review counts and install levels have a strong rank correlation (Spearman ρ = 0.968). Average stars have a much weaker relationship with installs (ρ = 0.027). The store reports install thresholds, so a listing marked 10,000+ may have more than 10,000 installs.

## Project deliverables

| File | Contents |
| --- | --- |
| [Original dataset](google-play/googleplaystore.csv) | 10,841 listings and 13 original columns |
| [Analysis script](google-play/analysis.py) | Data inspection, cleaning, statistics, visualization, feature engineering and validation |
| [Processed dataset](google-play/googleplaystore_processed.csv) | 9,659 distinct titles and 26 columns, including 13 engineered features |
| [Project README](google-play/README.md) | 14 findings, 10 plots, feature definitions, assumptions and limitations |
| [Statistical report](google-play/analysis_report.txt) | Missing values, outlier checks, category summaries, correlations and validation results |

## Method and findings

1. **Clean the data.** Remove 483 exact copies and one misaligned record. Resolve 698 additional repeated listings by keeping the latest update for each title, using review count to break ties.
2. **Check for bias.** Ratings are missing for 64.4% of titles below 1,000 installs and 4.0% of those at or above that threshold. The analysis preserves unrated titles for comparisons that do not require a score.
3. **Compare similar apps.** Free apps reached one million installs more frequently in all 13 categories with at least 15 free and 15 paid titles. This comparison cannot establish whether pricing caused the difference.
4. **Build useful features.** Update age, install bands, review percentiles and differences from category median size make it easier to compare apps with their peers. The script checks feature ranges, types and missing values, then reloads the exported CSV to verify the saved results.

## Reproduce the results

From the repository root, run the following commands with Python 3.12.

```bash
cd "milestone 2/google-play"
python -m pip install -r requirements.txt
python analysis.py
```

The script uses the included CSV and regenerates the processed dataset, statistical report and five two-panel figures. The latest recorded update is 8 August 2018, so the results describe a historical snapshot.
