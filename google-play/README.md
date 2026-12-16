# Google Play Store | Exploratory data analysis and feature engineering

**USN 4SF25CI184 · Section 3B**  
[Python analysis](analysis.py) · [Original CSV](googleplaystore.csv) · [Processed CSV](googleplaystore_processed.csv) · [Detailed results](analysis_report.txt)

**Does a high star rating signal a large audience?** In this historical sample, the number of reviews tracks install levels closely, while average stars have almost no rank correlation with installs. A five-star score also needs context. Of 271 titles with perfect scores, 215 had fewer than ten reviews.

The project examines how reach, pricing, category and update recency vary across Android app listings. It also checks how repeated listings and missing ratings change what can be inferred. The unit of analysis is one distinct app title. Each title receives equal weight.

## 1. Data and reproducibility

The [instructor-listed Google Play CSV](https://raw.githubusercontent.com/krishnaik06/playstore-Dataset/main/googleplaystore.csv) comes from [krishnaik06/playstore-Dataset](https://github.com/krishnaik06/playstore-Dataset). The [pinned version](https://raw.githubusercontent.com/krishnaik06/playstore-Dataset/11c1c3fb2af5de2acb6358a48a85377b363f0b96/googleplaystore.csv) matches the file included here. See the [source repository's license](LICENSE-source.txt). The latest recorded update is 8 August 2018. The exact collection date and sampling procedure are unknown.

| Stage | Rows | Columns | Pandas memory |
| --- | ---: | ---: | ---: |
| Original CSV | 10,841 | 13 | 7.27 MiB |
| Cleaned, one row per title | 9,659 | 13 | 4.29 MiB |
| After feature engineering | 9,659 | 26 | 5.25 MiB |

Memory includes the index and object contents, measured with `memory_usage(deep=True)`. Python versions can affect these estimates. The [report](analysis_report.txt) includes column names, data types, sample rows, missing values, summary statistics, group sizes, outlier checks and feature tests.

### Run the project

Use Python 3.12 and open a terminal in this `google-play` folder. The commands below work in an environment where `python` points to Python 3.12. A virtual environment is recommended.

```bash
python -m pip install -r requirements.txt
python analysis.py
```

The script reads the local CSV, checks its SHA-256 fingerprint, and regenerates the processed CSV, text report and five figures. It works offline after dependencies are installed. Success ends with `All checks passed`. Running it again overwrites only generated outputs. The original file stays unchanged. For a quick read, the figures and tables below are already available without running Python.

### What the original fields mean

| Original columns | Meaning and treatment |
| --- | --- |
| `App`, `Category`, `Genres` | Display title, broad store section and one or more semicolon-separated genre tags. |
| `Rating`, `Reviews` | Average stars on a 1–5 scale and the displayed review count. Individual reviews are unavailable. |
| `Installs` | A threshold such as `10,000+`. The cleaned value `installs_floor` is the published minimum. |
| `Size` | Download size in M or k, or a device-dependent label. The conversion uses 1,000 k per MB. |
| `Type`, `Price` | Free or paid listing and upfront price. The dollar sign is interpreted as USD. In-app purchases are outside this dataset. |
| `Content Rating` | Intended audience classification, distinct from user stars. |
| `Last Updated` | Most recent update date in this snapshot. It gives no release date or update history. |
| `Current Ver`, `Android Ver` | App version and listed Android requirement. Version strings may contain ranges or device-specific text. |

## 2. Cleaning decisions

| Step | Evidence and decision | Rows remaining |
| --- | --- | ---: |
| Read CSV | Preserve the original file and inspect all 13 columns. | 10,841 |
| Remove exact copies | 483 rows repeat all fields. Keeping them would give the same listing multiple votes. | 10,358 |
| Exclude a shifted row | Source index 10472 has category `1.9`, rating `19` and `Free` in the install field. Its category cannot be recovered reliably. | 10,357 |
| Standardize fields | Trim one title, check category and type labels, parse dates, convert prices, reviews, sizes and installs. Fill the single unknown type from its zero price. | 10,357 |
| Resolve repeated titles | 523 titles have multiple records. Keep the latest update, then the highest review count, then the first source row for ties. This removes another 698 rows. | 9,659 |

**Why title selection matters.** After removing exact copies and the invalid row, 39.1% of records show 1M+ installs. That share drops to 35.2% when each title counts once. Median reviews fall from 1,680 to 969. Repeated records disproportionately represent widely installed titles. Selecting the most reviewed record to break a tie can still favor higher review counts.

**Missing data.** The raw file has 1,474 missing ratings, eight missing current versions, three missing Android versions, one missing type and one missing content classification. The missing classification belongs to the shifted row. After cleaning, 1,463 ratings, eight current versions and two Android versions remain unknown. Another 1,229 titles explicitly vary in size by device. Their numeric sizes stay blank and a flag retains the reason. Rating statistics use the 8,196 observed scores. Other analyses retain unrated apps to avoid dropping many small titles.

**Outliers.** The script flags values below Q1 − 1.5 × IQR or above Q3 + 1.5 × IQR, where IQR = Q3 − Q1. Among paid titles, Q1 is USD 1.49 and Q3 is USD 4.99. The upper fence of USD 10.24 flags 73 prices. Mixing in free apps would make both quartiles zero. The review rule flags 1,657 counts above 73,563.75. These values are possible, so the analysis retains them, uses medians and logarithmic axes, and checks sensitivity to extreme prices. Eleven titles have more reviews than the displayed install minimum, which alone does not prove a data error.

## 3. Findings from the analysis

The univariate analysis covers ratings, reviews, category counts and prices. Bivariate comparisons use install thresholds and Spearman rank correlation, which compares ordering and accommodates tied install values. Multivariate comparisons split reach by category and payment type, then by recency and payment type. All counts in the figures can be checked in [the analysis report](analysis_report.txt).

### Category size and reach

![Counts and million-install shares for the nine largest categories](01_categories.png)

1. **Family has the most titles.** Family contains 1,874 of 9,659 titles (19.4%), followed by Game with 946 and Tools with 829. Together they represent 37.8% of the sample.
2. **Counts and percentages tell different stories.** Family has 565 titles at 1M+ installs and Game has 540. Relative to their category sizes, Game leads by 57.1% to 30.1%.
3. **Similar category sizes can hide very different audiences.** Medical and Productivity have 395 and 374 titles respectively. Only 18 Medical titles reach 1M+ (4.6%), compared with 147 in Productivity (39.3%).

### Star ratings and missing values

![Star rating histogram and missing rating percentages by install range](02_ratings.png)

4. **Scores cluster toward the top.** The median is 4.3 stars. Of 8,196 rated titles, 6,287 (76.7%) score at least 4.0. A four-star cutoff would retain most rated titles.
5. **Rating coverage varies sharply with reach.** Below 1,000 installs, 1,152 of 1,790 titles (64.4%) have no score. Across all higher bands, 311 of 7,869 (4.0%) lack a score. Filling these blanks with the overall mean would hide that imbalance.
6. **A perfect score often comes with little review history.** Of the 271 five-star titles, 215 (79.3%) have fewer than ten reviews. Only 56 have ten or more. A useful shortlist should show review counts beside stars.

### Reviews and installs

![Log-scale scatter plot of published install levels against review counts and a correlation heatmap](03_relationships.png)

7. **Review volume follows the install ranking.** Spearman ρ is 0.968 across 9,659 titles. The vertical stripes in the scatter plot reflect the store's fixed thresholds.
8. **The star average has a much weaker association.** Across 8,196 rated titles, ρ is 0.027 between stars and installs. High scores alone provide little information about a title's rank by reach.
9. **Reviews concentrate in a small group.** The 97 most reviewed titles, about 1% of the sample, account for 54.8% of reviews. The mean is about 216,765 reviews per title, while the median is 969.

### Pricing and the one-million threshold

![Free and paid shares at one million installs within categories and a histogram of paid prices](04_pricing.png)

10. **Free titles cross the threshold more often.** The share reaching 1M+ is 37.9% (3,376 of 8,905) for free titles and 2.9% (22 of 754) for paid ones. The median published thresholds are 100,000 and 1,000 respectively.
11. **The gap persists within categories.** Free titles have a higher 1M+ share in all 13 categories with at least 15 titles of each type. For Game, the shares are 61.5% and 11.0%. The minimum group size limits unstable comparisons, though some paid groups are still small.
12. **A few unusually expensive listings shift the average.** The paid median is USD 2.99 and the mean is USD 14.06. Excluding the 20 titles priced at USD 100 or more in a sensitivity check brings the mean down to USD 4.73. The full processed dataset retains those titles.

### Size and update recency

![Box plots of known download sizes and million-install shares grouped by update recency and listing type](05_context.png)

13. **A typical download size depends on category.** Among known sizes, Game has a median of 37 MB (862 titles) versus 4.2 MB for Tools (732 titles). This motivates comparing each app with its own category median.
14. **Recent updates coincide with greater reach.** Of titles updated within 90 days of the reference date, 49.9% reach 1M+, compared with 20.8% of older listings. The pattern appears for both free (52.1% versus 23.2%) and paid titles (6.5% versus 1.3%). Popular apps may also receive more developer attention.

## 4. The 13 engineered features

The cleaned columns keep the original information in standardized units. The following columns add comparisons or make specific questions easier to answer. Types below are the in-memory Pandas types. CSV readers may infer different types.

| Feature | Type | Logic and use | Missing |
| --- | --- | --- | ---: |
| `update_year` | int16 | Calendar year of the latest update for grouping maintenance periods. | 0 |
| `days_since_update` | int32 | Days from the update to 2018-08-08. Enables a reproducible 90-day comparison. | 0 |
| `log_reviews` | float64 | Natural log of 1 + reviews. Reduces the influence of very large counts and retains zeros. | 0 |
| `install_band` | category | Group floors at 1K, 10K, 100K, 1M and 10M. Each boundary starts the next band. Useful for comparing rating coverage. | 0 |
| `price_band` | category | Separate free titles, then group paid titles at USD 2, 5, 10 and 100 to inspect pricing segments. | 0 |
| `rating_missing` | bool | True when stars are unavailable. Measures how coverage differs across groups. | 0 |
| `device_dependent_size` | bool | True for a size that varies by device. Identifies which titles are excluded from size summaries. | 0 |
| `min_android_major` | Int8 | First major version in an Android requirement or range. Supports broad compatibility comparisons. Device-specific or absent requirements stay blank. | 994 |
| `primary_genre` | string | First genre tag. Groups related listings while preserving the full tag string. | 0 |
| `genre_tag_count` | int8 | Count semicolon-separated tags to distinguish single-tag from multi-tag titles. | 0 |
| `reviews_per_1k_floor` | float64 | 1,000 × reviews ÷ install floor. A rough review-density proxy. A zero denominator stays blank. | 15 |
| `category_review_pct` | float64 | Average tied review rank divided by category size, multiplied by 100. Measures review standing among peers. | 0 |
| `size_vs_category_mb` | float64 | Size minus the category median of known sizes. A positive number means larger than the category norm. | 1,229 |

**Example.** A 20 MB title would be 15.8 MB above the Tools median and 17 MB below the Game median. The difference from peers makes that comparison explicit. The review-density proxy can exceed 1,000 because the denominator is a minimum. It cannot be interpreted as the percentage of users leaving reviews.

**Validation.** The script checks distinct titles, allowed categories, ranges, feature types, null locations, band boundaries, date arithmetic, log inversion, genre parsing, group ranks, median differences and safe division. It reloads the exported CSV using the expected schema and checks every value against the original in-memory result.

**Leakage precautions.** This is a descriptive analysis. For a model predicting installs at launch, exclude the install floor, its band, the review-density ratio and all post-launch observations such as reviews, review ranks, ratings and later updates. A launch-time model would need historical launch records. For prediction at any other time, use only information available by that cutoff. Split the data before fitting group statistics or imputers, calculate training-row aggregates out of fold and use training-only reference values for held-out rows. Exclude the target and every transformation of it.

## 5. Limitations and conclusion

The CSV lacks package identifiers. Distinct apps with the same display title may have been merged, and renamed apps may remain separate. In fact, 85 repeated titles have conflicting categories. Case is preserved to avoid merging additional names. Device-dependent sizes and missing ratings restrict comparisons to observed values. A single historical snapshot cannot measure growth, prove that price or updates caused installs, or establish what is popular today.

**Conclusion.** For comparing audience reach, start with the published install bands and review counts. For comparing user satisfaction, show how much review history supports each score. The new features also make it possible to compare a title with similarly classified apps and to see which listings are absent from a rating or size analysis.
