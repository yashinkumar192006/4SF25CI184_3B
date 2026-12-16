"""Explore the supplied Google Play snapshot. Run with python analysis.py."""

from hashlib import sha256
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Works in a terminal, including on machines without a GUI.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "googleplaystore.csv"
CHECKSUM = "3e438f48161961933d26e99a8d9fc8ed79edfaa9fb34f8838e1ab4ec7a9fab91"
OUTPUT = HERE / "googleplaystore_processed.csv"
REFERENCE = pd.Timestamp("2018-08-08")  # Last update in the supplied snapshot.
FIELDS = {
    "App": "app", "Category": "category", "Rating": "rating", "Reviews": "reviews",
    "Size": "size_mb", "Installs": "installs_floor", "Type": "type", "Price": "price_usd",
    "Content Rating": "content_rating", "Genres": "genres", "Last Updated": "last_updated",
    "Current Ver": "current_ver", "Android Ver": "android_ver",
}
# Each feature's expected pandas dtype is also used to check the saved CSV.
FEATURES = {
    "update_year": "int16", "days_since_update": "int32",
    "log_reviews": "float64", "install_band": "category", "price_band": "category",
    "rating_missing": "bool", "device_dependent_size": "bool",
    "min_android_major": "Int8", "primary_genre": "string", "genre_tag_count": "int8",
    "reviews_per_1k_floor": "float64", "category_review_pct": "float64",
    "size_vs_category_mb": "float64",
}
REACH = ["<1K", "1K–<10K", "10K–<100K", "100K–<1M", "1M–<10M", "10M+"]
PRICES = ["Free", "Under $2", "$2–<5", "$5–<10", "$10–<100", "$100+"]
REPORT = []


def record(title, result):
    """Keep the analysis tables together in one text report."""
    body = result.to_string() if hasattr(result, "to_string") else str(result)
    REPORT.append(f"\n{title}\n{'-' * len(title)}\n{body}\n")


def profile(frame):
    return pd.DataFrame({
        "dtype": frame.dtypes.astype(str), "non_null": frame.count(),
        "missing": frame.isna().sum(), "missing_pct": (frame.isna().mean() * 100).round(2),
        "distinct": frame.nunique(),
    })


def dimensions(frame):
    memory = frame.memory_usage(index=True, deep=True).sum()
    return f"{len(frame):,} rows x {frame.shape[1]} columns | {memory:,} bytes ({memory / 2**20:.2f} MiB)"


# 1. Inspect the original CSV before changing any values.
def load():
    # A Git checkout may normalize CRLF to LF. Verify content with original line endings.
    original_bytes = SOURCE.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if sha256(original_bytes).hexdigest() != CHECKSUM:
        raise ValueError("The input differs from the original CSV. See the source link in README.md.")
    raw = pd.read_csv(SOURCE)
    assert list(raw) == list(FIELDS) and raw.shape == (10841, 13)
    initial_size = dimensions(raw)
    record("01  Original file", initial_size)
    record("Source fields and nulls", profile(raw))
    record("First five rows", raw.head())
    record("Original type labels, including missing values", raw.Type.value_counts(dropna=False))
    return raw, initial_size


# 2. Find structural errors, normalize units, then select one observation per title.
def clean(raw):
    duplicate = raw.duplicated()
    d = raw.loc[~duplicate].rename(columns=FIELDS).copy()
    # The invalid row has a numeric category, impossible stars and shifted text.
    problems = pd.DataFrame({
        "category": ~d.category.str.fullmatch(r"[A-Z_]+", na=False),
        "rating": d.rating.notna() & ~d.rating.between(1, 5),
        "reviews": ~d.reviews.str.fullmatch(r"\d+", na=False),
        "install_label": ~d.installs_floor.str.fullmatch(r"\d{1,3}(?:,\d{3})*\+?", na=False),
        "price": ~d.price_usd.str.fullmatch(r"\$?\d+(?:\.\d+)?", na=False),
        "type": d.type.notna() & ~d.type.isin(["Free", "Paid"]),
    })
    bad = problems.any(axis=1)
    record("02  Failed checks before exclusion (one row can fail multiple checks)", problems.sum())
    record("Excluded source records, zero-based index", raw.loc[d.index[bad]])
    assert bad.sum() == 1 and duplicate.sum() == 483
    d = d.loc[~bad].copy()
    record("Extra whitespace by text column", pd.Series({
        c: (d[c].notna() & d[c].ne(d[c].str.strip())).sum() for c in d.select_dtypes("object")
    }))
    for col in d.select_dtypes("object"):
        d[col] = d[col].str.strip().replace("", pd.NA)
    d["category"] = d.category.str.upper()
    d["type"] = d.type.str.title()
    d["reviews"] = d.reviews.astype("int64")
    d["installs_floor"] = d.installs_floor.str.replace(r"[+,]", "", regex=True).astype("int64")
    d["price_usd"] = d.price_usd.str.removeprefix("$").astype(float)
    d["last_updated"] = pd.to_datetime(d.last_updated, format="%B %d, %Y", errors="raise")
    # One listing has no type. Its zero price supplies the missing information.
    record("Missing type before price-based repair", d.loc[d.type.isna(), ["app", "price_usd"]])
    d.loc[d.type.isna() & d.price_usd.eq(0), "type"] = "Free"
    # Keep the information that a single download size cannot describe every device.
    varies = d.size_mb.eq("Varies with device")
    parts = d.size_mb.str.extract(r"^(\d+(?:\.\d+)?)([Mk])$")
    assert parts[0].isna().equals(varies)
    d["size_mb"] = (parts[0].astype(float) * parts[1].map({"M": 1.0, "k": 0.001})).round(4)
    assert d.type.isin(["Free", "Paid"]).all() and d.type.eq("Paid").equals(d.price_usd.gt(0))
    assert d.content_rating.isin(["Everyone", "Everyone 10+", "Teen", "Mature 17+",
                                   "Adults only 18+", "Unrated"]).all()
    assert d.rating.dropna().between(1, 5).all() and d.size_mb.dropna().gt(0).all()
    assert d[["reviews", "price_usd", "installs_floor"]].ge(0).all().all()
    assert d.app.notna().all() and d.last_updated.max() == REFERENCE
    record("Titles with multiple distinct values by field", d.groupby("app").nunique().gt(1).sum())
    # There is no package ID. Keep case distinct. Break remaining ties by source order.
    selected = (d.assign(source_order=d.index)
                .sort_values(["last_updated", "reviews", "source_order"], ascending=[False, False, True])
                .drop_duplicates("app").sort_index().drop(columns="source_order"))
    assert selected.app.is_unique and selected.shape == (9659, 13)
    record("Row accounting", f"Exact copies removed = {duplicate.sum()}\n"
           f"Structurally invalid = {bad.sum()}\nRepeated titles = {(d.app.value_counts() > 1).sum()}\n"
           f"Additional rows for repeated titles removed = {len(d) - len(selected)}")
    record("Effect of title selection", pd.DataFrame({
        label: {"rows": len(data), "median_reviews": data.reviews.median(),
                "share_at_least_1M": data.installs_floor.ge(1e6).mean(),
                "mean_observed_rating": data.rating.mean()}
        for label, data in [("After exact deduplication and repair", d), ("One per title", selected)]
    }).T)
    selected = selected.reset_index(drop=True)
    cleaned_size = dimensions(selected)
    record("Cleaned data", cleaned_size)
    record("Cleaned fields and nulls", profile(selected))
    record("Reviews above displayed install floor (a floor can understate installs)",
           selected.loc[selected.reviews.gt(selected.installs_floor), ["app", "reviews", "installs_floor"]])
    return selected, cleaned_size


# 3. Summarize original variables. Use pairwise observed values for rank correlations.
def describe(d):
    num = d[["rating", "reviews", "installs_floor", "size_mb", "price_usd"]]
    record("03  Numerical summary", num.describe().T.round(4))
    record("Categorical summary", d.select_dtypes(include="object").describe().T)
    record("Content rating distribution", d.content_rating.value_counts())
    record("Year of most recent update", d.last_updated.dt.year.value_counts().sort_index())
    rho = num.corr(method="spearman")
    valid = num.notna().astype(int)
    record("Spearman rank correlations", rho.round(4))
    record("Number of complete pairs behind each coefficient", valid.T @ valid)
    paid = d.loc[d.type.eq("Paid"), "price_usd"]
    # Mixing free and paid apps would give a zero price IQR. Use paid apps only.
    fences = []
    for name, series in [("Paid price", paid), ("Reviews", d.reviews), ("Size MB", d.size_mb),
                         ("Rating", d.rating), ("Install floor", d.installs_floor)]:
        q1, q3 = series.quantile([0.25, 0.75])
        lower, upper = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        fences.append([name, series.count(), q1, q3, lower, upper,
                       series.lt(lower).sum(), series.gt(upper).sum()])
    record("Tukey fences, flagged values retained", pd.DataFrame(
        fences, columns=["variable", "n", "Q1", "Q3", "low", "high", "below", "above"]).round(4))
    record("Paid price sensitivity", paid.describe().to_string() +
           f"\nUSD 100 or more = {paid.ge(100).sum()}\nMean below USD 100 = {paid[paid < 100].mean():.4f}")
    record("Five highest listed prices", d.nlargest(5, "price_usd")[["app", "price_usd", "installs_floor"]])
    n_top = int(np.ceil(len(d) * .01))
    record("Review concentration and star ratings",
           f"Top {n_top} titles' share of reviews = {d.reviews.nlargest(n_top).sum()/d.reviews.sum():.3%}\n"
           f"At least 4 stars = {d.rating.ge(4).sum()} of {d.rating.count()}\n"
           f"Below 10 reviews among perfect scores = {d.loc[d.rating.eq(5), 'reviews'].lt(10).sum()} "
           f"of {d.rating.eq(5).sum()}")
    return rho


# 4. Add interpretable features. Group statistics here describe only this snapshot.
def engineer(cleaned):
    d = cleaned.copy()
    d["update_year"] = d.last_updated.dt.year
    d["days_since_update"] = (REFERENCE - d.last_updated).dt.days
    d["log_reviews"] = np.log1p(d.reviews)
    d["install_band"] = pd.cut(d.installs_floor, [0, 1e3, 1e4, 1e5, 1e6, 1e7, np.inf],
                               labels=REACH, right=False)
    d["price_band"] = pd.cut(d.price_usd, [-1, 0, 1.99, 4.99, 9.99, 99.99, np.inf], labels=PRICES)
    d["rating_missing"] = d.rating.isna()
    d["device_dependent_size"] = d.size_mb.isna()  # Verified against raw size text in clean().
    d["min_android_major"] = d.android_ver.str.extract(r"^(\d+)", expand=False)
    tags = d.genres.str.split(";")
    d["primary_genre"] = tags.str[0].str.strip()
    d["genre_tag_count"] = tags.str.len()
    # A proxy only. Exact downloads are unknown, and dividing by zero has no meaning.
    d["reviews_per_1k_floor"] = 1000 * d.reviews / d.installs_floor.where(d.installs_floor.gt(0))
    by_category = d.groupby("category")
    d["category_review_pct"] = 100 * by_category.reviews.rank(method="average", pct=True)
    d["size_vs_category_mb"] = d.size_mb - by_category.size_mb.transform("median")
    return d.astype(FEATURES)


def validate(d):
    """Check feature validity, null locations, units and relationships to the input."""
    assert d.shape == (9659, 26) and d.app.is_unique
    assert d[list(FEATURES)].dtypes.astype(str).to_dict() == FEATURES
    unknown_android = d.android_ver.isna() | d.android_ver.eq("Varies with device")
    expected_nulls = {"min_android_major": unknown_android, "size_vs_category_mb": d.size_mb.isna(),
                      "reviews_per_1k_floor": d.installs_floor.eq(0)}
    for name in FEATURES:
        if name in expected_nulls:
            assert d[name].isna().equals(expected_nulls[name]), name
        else:
            assert d[name].notna().all(), name
    assert np.isfinite(d.select_dtypes("number").to_numpy(dtype=float, na_value=0)).all()
    assert d.update_year.eq(d.last_updated.dt.year).all()
    assert d.days_since_update.ge(0).all()
    assert (d.last_updated + pd.to_timedelta(d.days_since_update, unit="D")).eq(REFERENCE).all()
    np.testing.assert_allclose(np.expm1(d.log_reviews), d.reviews)
    assert d.rating_missing.equals(d.rating.isna()) and d.device_dependent_size.equals(d.size_mb.isna())
    assert d.min_android_major.dropna().between(1, 8).all()
    assert d.loc[~unknown_android, "android_ver"].str.split(".").str[0].astype(int).eq(
        d.min_android_major.dropna()).all()
    assert d.primary_genre.eq(d.genres.str.partition(";")[0]).all()
    assert d.genre_tag_count.eq(d.genres.str.count(";") + 1).all()
    assert d.category_review_pct.between(0, 100, inclusive="right").all()
    for _, peers in d.groupby("category"):
        np.testing.assert_allclose(peers.category_review_pct,
                                   peers.reviews.rank() * 100 / len(peers))
        np.testing.assert_allclose(peers.size_vs_category_mb + peers.size_mb.median(),
                                   peers.size_mb, atol=1e-9, equal_nan=True)
    positive = d.installs_floor.gt(0)
    np.testing.assert_allclose((d.reviews_per_1k_floor * d.installs_floor)[positive],
                               1000 * d.reviews[positive])
    assert d.install_band.cat.codes.eq(np.searchsorted([1e3, 1e4, 1e5, 1e6, 1e7],
                                                       d.installs_floor, side="right")).all()
    assert d.price_band.cat.codes.eq(np.searchsorted([.01, 2, 5, 10, 100],
                                                     d.price_usd, side="right")).all()
    record("04  Validated engineered columns", profile(d[list(FEATURES)]))
    record("Feature value ranges", d[list(FEATURES)].describe(include="all").T)


# 5. Use the new features to compare groups and check interpretation.
def summarize(data):
    d = data.assign(million=data.installs_floor.ge(1_000_000),
                    recent=data.days_since_update.le(90))
    summary = dict(titles=("app", "size"), rated=("rating", "count"),
                   rating_mean=("rating", "mean"), reviews_median=("reviews", "median"),
                   installs_median=("installs_floor", "median"), size_n=("size_mb", "count"),
                   size_median_mb=("size_mb", "median"), million_count=("million", "sum"),
                   million_share=("million", "mean"))
    cat = d.groupby("category").agg(**summary).sort_values("titles", ascending=False)
    record("05  Categories ordered by number of titles", cat.round(5))
    for col in ["type", "price_band", "recent", "genre_tag_count", "device_dependent_size"]:
        record(f"Comparison by {col}", d.groupby(col, observed=True).agg(**summary).round(5))
    bands = d.groupby("install_band", observed=True).agg(**summary, missing=("rating_missing", "sum"),
                                                        missing_share=("rating_missing", "mean"))
    record("Rating availability by install band", bands.round(5))
    record("Rating missingness below and above 1,000", d.groupby(d.installs_floor.ge(1000))
           .rating_missing.agg(["size", "sum", "mean"]))
    record("Perfect scores by review count among rated titles",
           pd.crosstab(d.reviews.lt(10).rename("under_10_reviews"),
                       d.rating.dropna().eq(5).rename("five_stars")))
    grouped = d.groupby(["category", "type"]).million.agg(["size", "sum", "mean"]).unstack()
    # Specify sample support before comparing categories. Keep both group sizes in the report.
    comparison = grouped.loc[grouped["size"].fillna(0).ge(15).all(axis=1)]
    record("Categories with at least 15 of each type, counts and shares at 1M+", comparison.round(5))
    record("Recency and monetization together", d.groupby(["type", "recent"]).agg(**summary).round(5))
    return cat, bands, comparison["mean"]


# 6. Draw five pairs of plots using fixed colors and the same source data as the tables.
INK, TEAL, ORANGE, BLUE, SOFT = "#172F46", "#027A73", "#C75628", "#355DA1", "#DDE6EC"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False,
                     "axes.edgecolor": SOFT, "axes.labelcolor": INK, "text.color": INK,
                     "axes.titleweight": "bold", "axes.titlepad": 12, "xtick.color": INK,
                     "ytick.color": INK, "xtick.major.size": 0, "ytick.major.size": 0,
                     "axes.axisbelow": True, "grid.color": SOFT, "grid.linewidth": .8})


def panels(number, title, note, left=.135, gap=.42):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
    fig.subplots_adjust(left=left, right=.96, bottom=.175, top=.74, wspace=gap)
    fig.text(.045, .915, f"GOOGLE PLAY    /    {number:02d}", weight="bold", color=TEAL, fontsize=10)
    fig.text(.045, .845, title, weight="bold", fontsize=18)
    fig.text(.045, .037, note, color="#405666", fontsize=10)
    return fig, *axes


def save(fig, name):
    fig.savefig(HERE / name, dpi=145, facecolor="white")
    plt.close(fig)


def plot_catalog(cat):
    top = cat.head(9).iloc[::-1]
    labels = top.index.str.replace("_", " ").str.title()
    f, a, b = panels(1, "Family has more titles, but Games has a higher share at 1M+ installs",
                     "Nine largest categories by title count. Both panels use the same order. "
                     "Shares use all titles in each category.", left=.16, gap=.48)
    for ax, series, label, pattern, color in [
        (a, top.titles, "Unique titles", "{:,.0f}", BLUE),
        (b, top.million_share, "Share with 1M+ installs", "{:.1%}", TEAL),
    ]:
        bars = ax.barh(labels, series, color=color, height=.63)
        ax.bar_label(bars, labels=[pattern.format(v) for v in series], padding=5, fontsize=9)
        ax.set_xlim(0, 1.23 * series.max())
        ax.set_title(label, loc="left")
        ax.grid(axis="x")
    b.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    save(f, "01_categories.png")


def plot_ratings(d, bands):
    f, a, b = panels(2, "Small install bands have the most missing ratings",
                     "The histogram includes rated titles only. Each percentage on the right uses "
                     "every title in that install band. K = thousand, M = million.", left=.085, gap=.5)
    a.hist(d.rating.dropna(), bins=np.arange(.95, 5.1, .1), color=BLUE, rwidth=.84)
    a.axvline(d.rating.median(), color=ORANGE, lw=2, label=f"Median  {d.rating.median():.1f}")
    a.legend(loc="upper left", frameon=False)
    a.grid(axis="y")
    a.set(xlabel="Average stars", ylabel="Number of titles", xticks=[1, 2, 3, 4, 5])
    a.set_title(f"Observed ratings  ·  {d.rating.count():,} titles", loc="left")
    shares = bands.missing_share.iloc[::-1]
    bars = b.barh(shares.index.astype(str), shares, color=TEAL, height=.58)
    b.bar_label(bars, labels=[f"{v:.1%}" for v in shares], padding=5)
    b.set_xlim(0, .8)
    b.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    b.grid(axis="x")
    b.set_title("Share missing a rating by install band", loc="left")
    save(f, "02_ratings.png")


def plot_relationships(d, rho):
    f, a, b = panels(3, "Review counts track installs much more closely than stars do",
                     "Left panel uses log scales after adding 1 to retain zeros. "
                     "Right panel uses the original ranks and all available pairs.", left=.085, gap=.36)
    a.scatter(1 + d.installs_floor, 1 + d.reviews, s=10, color=TEAL, alpha=.22, edgecolors="none")
    a.set(xscale="log", yscale="log", xlabel="Install lower bound + 1", ylabel="Reviews + 1")
    a.grid()
    a.set_title("Reviews by published install threshold", loc="left")
    names = ["Stars", "Reviews", "Installs", "Size", "Price"]
    b.imshow(rho, cmap="RdBu", vmin=-1, vmax=1)
    b.set_xticks(range(5), names, fontsize=9)
    b.set_yticks(range(5), names, fontsize=9)
    b.set_title("Spearman rank correlation", loc="left")
    for (row, col), val in np.ndenumerate(rho.to_numpy()):
        b.text(col, row, f"{val:.2f}", ha="center", va="center",
               color="white" if abs(val) > .58 else INK, fontsize=10)
    save(f, "03_relationships.png")


def plot_pricing(d, groups):
    f, a, b = panels(4, "Free titles reach 1M installs more often in all 13 groups shown",
                     "Left panel includes categories with at least 15 free and 15 paid titles. "
                     "Right panel includes all paid titles. Dollar amounts are listed prices.", left=.19, gap=.31)
    g = groups.sort_values("Free")
    y = np.arange(len(g))
    a.hlines(y, g.Paid, g.Free, color="#AFC3CF", lw=2)
    a.scatter(g.Paid, y, color=ORANGE, label="Paid", s=35, zorder=3)
    a.scatter(g.Free, y, color=TEAL, label="Free", s=35, zorder=3)
    a.set_yticks(y, g.index.str.replace("_", " ").str.title(), fontsize=9)
    a.set_xlim(-.02, .72)
    a.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    a.legend(loc="lower right", frameon=False)
    a.grid(axis="x")
    a.set_title("Share with 1M+ installs by type", loc="left")
    paid = d.loc[d.type.eq("Paid"), "price_usd"]
    b.hist(paid, bins=np.geomspace(.9, 450, 32), color=BLUE, rwidth=.92)
    b.set_xscale("log")
    b.set_xticks([1, 3, 10, 30, 100, 400], ["1", "3", "10", "30", "100", "400"])
    b.set(xlabel="Listed price in USD (log scale)", ylabel="Number of paid titles")
    b.axvline(paid.median(), color=TEAL, lw=2, label=f"Median  USD {paid.median():.2f}")
    b.axvline(paid.mean(), color=ORANGE, lw=2, label=f"Mean  USD {paid.mean():.2f}")
    b.grid(axis="y")
    b.legend(frameon=False)
    b.set_title("Paid prices have a long upper tail", loc="left")
    save(f, "04_pricing.png")


def plot_context(d, cat):
    f, a, b = panels(5, "Download sizes vary by category and reach varies by update recency",
                     "Boxes show the middle 50% of known sizes in the six largest categories. "
                     "Update recency is measured as of 8 August 2018.", left=.155, gap=.32)
    categories = cat.head(6).sort_values("size_median_mb").index
    vals = [d.loc[d.category.eq(c), "size_mb"].dropna() for c in categories]
    a.boxplot(vals, orientation="horizontal", patch_artist=True, widths=.55,
              tick_labels=categories.str.title(), boxprops={"facecolor": "#98D9D2", "edgecolor": TEAL},
              medianprops={"linewidth": 2, "color": INK}, whiskerprops={"color": TEAL},
              capprops={"color": TEAL}, flierprops={"markersize": 3, "markeredgecolor": TEAL, "alpha": .33})
    a.grid(axis="x")
    a.set_xlabel("Download size in MB")
    a.set_title("Size varies by category", loc="left")
    recent = d.days_since_update.le(90)
    reach = d.installs_floor.ge(1e6).groupby([d.type, recent]).mean().unstack()
    x = np.arange(2)
    for offset, flag, label, color in [(-.18, False, "Over 90 days", BLUE), (.18, True, "0–90 days", TEAL)]:
        bars = b.bar(x + offset, reach[flag], width=.33, label=label, color=color)
        b.bar_label(bars, labels=[f"{s:.1%}" for s in reach[flag]], padding=4)
    b.set_xticks(x, reach.index)
    b.set_ylim(0, .67)
    b.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    b.grid(axis="y")
    b.legend(frameon=False, loc="upper right")
    b.set_title("Share with 1M+ installs by update recency", loc="left")
    save(f, "05_context.png")


def main():
    REPORT.clear()
    raw, original_dimensions = load()
    cleaned, cleaned_dimensions = clean(raw)
    rho = describe(cleaned)
    final = engineer(cleaned)
    validate(final)
    cat, bands, comparison = summarize(final)
    plot_catalog(cat)
    plot_ratings(final, bands)
    plot_relationships(final, rho)
    plot_pricing(final, comparison)
    plot_context(final, cat)
    final.to_csv(OUTPUT, index=False, date_format="%Y-%m-%d", lineterminator="\n")
    # CSV does not store pandas types. Restore the schema and compare every value.
    types = final.dtypes.drop("last_updated").to_dict()
    back = pd.read_csv(OUTPUT, dtype=types, parse_dates=["last_updated"], float_precision="round_trip")
    pd.testing.assert_frame_equal(back, final, check_exact=True)
    record("06  Final dataset", dimensions(final))
    record("Validation", "All feature checks passed. Saved CSV matches the in-memory table.")
    report = "\n".join(REPORT)
    (HERE / "analysis_report.txt").write_text(report, encoding="utf-8")
    # Full Unicode report is saved even if the local terminal cannot display every title.
    print("Input:", original_dimensions)
    print("Cleaned:", cleaned_dimensions)
    print("Processed:", dimensions(final))
    print("All checks passed. See analysis_report.txt and the five PNG figures.")


if __name__ == "__main__":
    main()
