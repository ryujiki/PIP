"""Download World Bank data and calculate the three research results."""

import argparse
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
import warnings
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests


START_YEAR = 2010
LAST_YEAR = 2024
MIN_COVERAGE = 0.80
API_URL = "https://api.worldbank.org/v2"
INDICATORS = {"internet": "IT.NET.USER.ZS", "gdp": "NY.GDP.PCAP.KD"}
CACHE = Path(__file__).resolve().parent / "data" / "world_bank.csv"


def fetch_pages(session, endpoint, **parameters):
    """Return all JSON records for an API endpoint and its query parameters."""
    records = []
    page = 1
    while True:
        # A page is stored only after a successful response, even after a retry.
        query = {"format": "json", "per_page": 1000, "page": page, **parameters}
        for attempt in range(3):
            try:
                response = session.get(f"{API_URL}/{endpoint}", params=query, timeout=(5, 25))
                response.raise_for_status()
                break
            except requests.RequestException as error:
                status = error.response.status_code if error.response is not None else None
                temporary = (
                    isinstance(error, (requests.Timeout, requests.ConnectionError))
                    or status in (429, 500, 502, 503, 504)
                )
                if attempt == 2 or not temporary:
                    raise ValueError(f"World Bank request failed for {endpoint}, page {page}: {error}") from error
                # Respect short Retry-After hints. A longer one is a reason to use the snapshot.
                retry_after = error.response.headers.get("Retry-After", "") if error.response is not None else ""
                if retry_after.isdigit() and int(retry_after) > 30:
                    raise ValueError(f"World Bank asked the client to retry later for {endpoint}.") from error
                sleep(max(2 ** attempt, int(retry_after)) if retry_after.isdigit() else 2 ** attempt)

        # The API returns a metadata dictionary followed by the page's list.
        try:
            metadata, rows = response.json()
            last_page = int(metadata["pages"])
            total = int(metadata["total"])
            if not isinstance(rows, list) or not rows or int(metadata["page"]) != page or last_page < page:
                raise ValueError("Empty page or unexpected pagination metadata.")
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError(f"Invalid World Bank JSON for {endpoint}, page {page}.") from error
        records.extend(rows)
        if page == last_page:
            if len(records) != total:
                raise ValueError(f"Incomplete World Bank response for {endpoint}.")
            return records
        page += 1


def prepare_panel(countries, indicator_rows):
    """Join country metadata and both indicators into a complete economy-year grid."""
    # World Bank aggregates have region ID NA. The remaining reporting economies
    # include separately reported territories. We use economy to cover both cases.
    economies = pd.DataFrame(
        [
            {"code": row["id"], "economy": row["name"], "region": row["region"]["value"]}
            for row in countries
            if row["region"]["id"] != "NA" and row["region"]["value"] != "Aggregates"
        ]
    ).drop_duplicates()
    if economies.empty or economies["code"].duplicated().any():
        raise ValueError("World Bank economy metadata is empty or contains conflicting entries.")

    # Build the grid first so that even a completely absent series is counted as missing.
    years = pd.DataFrame({"year": range(START_YEAR, LAST_YEAR + 1)})
    panel = economies.merge(years, how="cross")
    valid_codes = set(economies["code"])
    for column in INDICATORS:
        rows = [
            {"code": row["countryiso3code"], "year": int(row["date"]), column: row["value"]}
            for row in indicator_rows[column]
            if row["countryiso3code"] in valid_codes and row["value"] is not None
        ]
        if not rows:
            raise ValueError(f"No valid economy observations found for {INDICATORS[column]}.")
        observed = pd.DataFrame(rows).drop_duplicates()
        observed[column] = pd.to_numeric(observed[column], errors="raise")
        if observed.duplicated(["code", "year"]).any():
            raise ValueError(f"Conflicting duplicate observations for {INDICATORS[column]}.")
        panel = panel.merge(observed, on=["code", "year"], how="left", validate="one_to_one")

    # Record the retrieval day for the displayed provenance and offline snapshot.
    panel["retrieved_on"] = datetime.now(ZoneInfo("Europe/Berlin")).date().isoformat()
    return panel.sort_values(["economy", "code", "year"]).reset_index(drop=True)


def validate_panel(panel):
    """Reject an incomplete or invalid snapshot before it is analysed or saved."""
    needed = {"code", "economy", "region", "year", "internet", "gdp", "retrieved_on"}
    if panel.empty or not needed.issubset(panel.columns):
        raise ValueError("The dataset is empty or its columns are incomplete.")
    if panel[["code", "economy", "region", "year", "retrieved_on"]].isna().any().any():
        raise ValueError("The dataset contains incomplete economy or date metadata.")
    if panel.duplicated(["code", "year"]).any():
        raise ValueError("The dataset contains duplicate economy-year rows.")
    years = set(range(START_YEAR, LAST_YEAR + 1))
    if set(panel["year"]) != years or len(panel) != panel["code"].nunique() * len(years):
        raise ValueError("The dataset is missing rows from the economy-year grid.")
    if panel["retrieved_on"].nunique() != 1:
        raise ValueError("The dataset combines multiple retrieval days.")
    internet = panel["internet"].dropna()
    gdp = panel["gdp"].dropna()
    if internet.empty or not internet.between(0, 100).all():
        raise ValueError("Internet use must contain observations in the range from 0 to 100%.")
    if gdp.empty or not (np.isfinite(gdp) & (gdp > 0)).all():
        raise ValueError("Real GDP per capita must contain finite, positive values.")


def load_data(refresh=False, cache_path=CACHE):
    """Return the validated panel and source label, with a fallback after API failure."""
    cache_path = Path(cache_path)
    saved = None
    snapshot_error = "no local snapshot"
    if cache_path.is_file():
        try:
            saved = pd.read_csv(cache_path)
            validate_panel(saved)
        except (OSError, ValueError, TypeError) as error:
            saved = None
            snapshot_error = f"invalid local snapshot ({error})"
    if saved is not None and not refresh:
        return saved, "Local snapshot"

    try:
        with requests.Session() as session:
            countries = fetch_pages(session, "country")
            rows = {
                column: fetch_pages(
                    session, f"country/all/indicator/{indicator}",
                    date=f"{START_YEAR}:{LAST_YEAR}", source=2,
                )
                for column, indicator in INDICATORS.items()
            }
        panel = prepare_panel(countries, rows)
        validate_panel(panel)
    except (ValueError, KeyError, TypeError) as error:
        if saved is not None:
            warnings.warn(f"World Bank refresh failed. Using the local snapshot. {error}", stacklevel=2)
            return saved, "Local snapshot · refresh failed"
        raise ValueError(f"Unable to load research data ({snapshot_error}). {error}") from error

    # Write a complete temporary file before replacing the previous snapshot.
    # A connection or disk error therefore cannot overwrite a usable snapshot.
    temporary_path = None
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=cache_path.parent, delete=False) as file:
            temporary_path = Path(file.name)
            panel.to_csv(file, index=False)
        temporary_path.replace(cache_path)
    except OSError as error:
        warnings.warn(f"Using live data. Could not save the local snapshot. {error}", stacklevel=2)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return panel, "World Bank API"


def coverage(panel):
    """Count observed and missing indicator values by year, including complete pairs."""
    data = panel.assign(paired=panel[["internet", "gdp"]].notna().all(axis=1))
    counts = data.groupby("year").agg(
        economies=("code", "size"), internet=("internet", "count"),
        gdp=("gdp", "count"), paired=("paired", "sum"),
    )
    counts["internet_missing"] = counts["economies"] - counts["internet"]
    counts["gdp_missing"] = counts["economies"] - counts["gdp"]
    counts["paired_share"] = counts["paired"] / counts["economies"]
    return counts


def select_end_year(counts, minimum=MIN_COVERAGE):
    """Pick the latest year meeting the common coverage threshold for both indicators."""
    eligible = counts.loc[(counts.index > START_YEAR) & (counts["paired_share"] >= minimum)]
    if eligible.empty:
        raise ValueError(f"No year after {START_YEAR} has at least {minimum:.0%} coverage for both indicators.")
    return int(eligible.index.max())


def correlations(x, y):
    """Return Pearson and Spearman coefficients using the same paired observations."""
    pairs = pd.concat([x.rename("x"), y.rename("y")], axis=1).dropna()
    if len(pairs) < 3 or pairs["x"].nunique() < 2 or pairs["y"].nunique() < 2:
        return {"pearson": np.nan, "spearman": np.nan}
    # Spearman is Pearson applied to ranks, with average ranks for tied values.
    return {
        "pearson": pairs["x"].corr(pairs["y"]),
        "spearman": pairs["x"].rank().corr(pairs["y"].rank()),
    }


def prosperity(panel, year):
    """Return complete cross-sectional observations and level/log correlations."""
    sample = panel.loc[panel["year"].eq(year)].dropna(subset=["internet", "gdp"]).copy()
    stats = correlations(sample["internet"], sample["gdp"])
    # A log transform compresses high GDP values and measures relative scale.
    stats["log_pearson"] = correlations(sample["internet"], np.log10(sample["gdp"]))["pearson"]
    return sample, stats


def growth(panel, start, end):
    """Return endpoint changes and correlations, including a baseline adjustment."""
    columns = ["code", "economy", "region", "internet", "gdp"]
    first = panel.loc[panel["year"].eq(start), columns].dropna()
    last = panel.loc[panel["year"].eq(end), ["code", "internet", "gdp"]].dropna()
    sample = first.merge(last, on="code", suffixes=("_start", "_end"), validate="one_to_one")

    sample["internet_gain"] = sample["internet_end"] - sample["internet_start"]
    sample["gdp_growth"] = 100 * (sample["gdp_end"] / sample["gdp_start"] - 1)
    stats = correlations(sample["internet_gain"], sample["gdp_growth"])
    stats["adjusted_pearson"] = np.nan
    baseline = sample["internet_start"]
    if len(sample) >= 4 and baseline.nunique() > 1:
        # Regress both changes on initial internet use and correlate the residuals.
        # This is a linear adjustment for initial internet use only.
        residuals = []
        for column in ("internet_gain", "gdp_growth"):
            slope, intercept = np.polyfit(baseline, sample[column], 1)
            residuals.append(sample[column] - (intercept + slope * baseline))
        if all(residual.std() > 1e-10 for residual in residuals):
            stats["adjusted_pearson"] = correlations(*residuals)["pearson"]
    return sample, stats


def divide(panel, start, end):
    """Return annual internet-use statistics on a fixed, complete economy cohort."""
    years = range(start, end + 1)
    wide = (
        panel.loc[panel["year"].between(start, end)]
        .pivot(index="code", columns="year", values="internet")
        .reindex(columns=years)
        .dropna()
    )
    # Quantiles use linear interpolation and the SD uses the sample denominator n−1.
    summary = pd.DataFrame({
        "median": wide.median(),
        "std": wide.std(),
        "iqr": wide.quantile(0.75) - wide.quantile(0.25),
        "p90_p10": wide.quantile(0.90) - wide.quantile(0.10),
        "p10": wide.quantile(0.10),
        "p90": wide.quantile(0.90),
    })
    return summary, wide.index


def style_figure(figure, height=355):
    """Apply readable chart defaults shared by the notebook and dashboard."""
    figure.update_layout(
        template="plotly_white", height=height, margin=dict(l=12, r=16, t=16, b=14),
        font=dict(family="Inter, Segoe UI, sans-serif", size=13, color="#34465a"),
        hoverlabel=dict(bgcolor="#142839", font_color="white"),
        legend=dict(orientation="h", y=1.03, x=0, yanchor="bottom", title_text=""),
        paper_bgcolor="white", plot_bgcolor="white",
    )
    figure.update_xaxes(gridcolor="#e8eef3", zerolinecolor="#d9e3ec", automargin=True)
    figure.update_yaxes(gridcolor="#e8eef3", zerolinecolor="#d9e3ec", automargin=True)
    return figure


def scatter_figure(sample, question, log_scale=True):
    """Plot economy points and show the source values in the hover labels."""
    if question == "prosperity":
        figure = px.scatter(
            sample, x="internet", y="gdp", hover_name="economy", log_y=log_scale,
            labels={"internet": "Internet use (% of population)", "gdp": "Real GDP per capita (2015 US$)"},
            hover_data={"internet": ":.1f", "gdp": ":$,.0f", "region": True},
            color_discrete_sequence=["#087c72"],
        )
        figure.update_xaxes(range=[-2, 102], ticksuffix="%")
        # Use log-spaced positions with readable dollar labels inside the plot.
        if log_scale:
            figure.update_yaxes(tickvals=[250, 1000, 5000, 20000, 100000], ticktext=["$250", "$1k", "$5k", "$20k", "$100k"])
        else:
            figure.update_yaxes(tickprefix="$", separatethousands=True)
    else:
        # Fixed starting bands make the colors comparable across different filters.
        sample = sample.assign(
            baseline=pd.cut(
                sample["internet_start"], bins=[-1, 20, 50, 101], right=False,
                labels=["Below 20%", "20% to under 50%", "50% and above"],
            )
        )
        figure = px.scatter(
            sample, x="internet_gain", y="gdp_growth", hover_name="economy", color="baseline",
            category_orders={"baseline": ["Below 20%", "20% to under 50%", "50% and above"]},
            color_discrete_sequence=["#077c70", "#4869ac", "#985b24"],
            labels={"internet_gain": "Change in internet use (pp)", "gdp_growth": "Change in real GDP per capita (%)",
                    "baseline": "Initial internet use", "internet_start": "Initial internet use (%)"},
            hover_data={"internet_gain": ":.1f", "gdp_growth": ":.1f", "internet_start": ":.1f", "baseline": False},
        )
    figure.update_traces(marker=dict(size=9, opacity=0.76, line=dict(width=0.7, color="white")))
    return style_figure(figure, height=400)


def divide_figure(summary, distribution=True):
    """Plot the median and quantile band, or the three dispersion measures."""
    figure = go.Figure()
    years = summary.index
    if distribution:
        # Fill the space between the lower and upper quantile using two traces.
        figure.add_scatter(x=years, y=summary["p10"], name="10th percentile",
                           line=dict(color="#a8d7ce", width=1), showlegend=False,
                           hovertemplate="%{y:.1f}%<extra>10th percentile</extra>")
        figure.add_scatter(x=years, y=summary["p90"], name="10th–90th percentile",
                           line=dict(color="#a8d7ce", width=1), fill="tonexty", fillcolor="rgba(8,124,114,.13)",
                           hovertemplate="%{y:.1f}%<extra>90th percentile</extra>")
        figure.add_scatter(x=years, y=summary["median"], name="Median", mode="lines+markers",
                           line=dict(color="#087c72", width=3), marker=dict(size=6),
                           hovertemplate="%{y:.1f}%<extra>Median</extra>")
        figure.update_yaxes(title="Internet use", range=[0, 104], ticksuffix="%")
    else:
        lines = [
            ("p90_p10", "90th–10th percentile gap", "#087c72", "solid"),
            ("iqr", "Interquartile range", "#5574b1", "dash"),
            ("std", "Standard deviation", "#a36730", "dot"),
        ]
        for column, label, color, dash in lines:
            figure.add_scatter(x=years, y=summary[column], name=label, mode="lines+markers",
                               line=dict(color=color, width=2.5, dash=dash), marker=dict(size=5),
                               hovertemplate="%{y:.1f} pp<extra>" + label + "</extra>")
        figure.update_yaxes(title="Spread (percentage points)", rangemode="tozero")
    figure.update_xaxes(tickmode="linear", dtick=2 if len(years) > 8 else 1)
    figure.update_layout(hovermode="x unified")
    styled = style_figure(figure)
    styled.update_layout(margin_t=50)
    return styled


if __name__ == "__main__":
    # Running this module directly provides a quick, reproducible data check.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Download a fresh World Bank snapshot.")
    args = parser.parse_args()
    try:
        data, source = load_data(refresh=args.refresh)
        availability = coverage(data)
        print(f"{source} | retrieved {data['retrieved_on'].iloc[0]} | end year {select_end_year(availability)}")
        print(availability.round(3).to_string())
    except ValueError as error:
        parser.exit(1, f"{error}\n")
