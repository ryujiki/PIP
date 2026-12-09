"""Present the three research questions using the shared World Bank analysis."""

from math import isfinite

import pandas as pd
import streamlit as st

from main import (
    LAST_YEAR, MIN_COVERAGE, START_YEAR, coverage, divide, divide_figure,
    growth, growth_group_figure, load_data, prosperity, scatter_figure, select_end_year,
)


VIEWS = ("Overview", "Internet & prosperity", "Adoption & growth", "The digital divide", "Methodology & data")
WORLD_BANK = "https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api"


def metrics(items):
    """Show each headline figure with its unit, period and sample."""
    for column, (label, value, note) in zip(st.columns(len(items), border=True), items):
        with column:
            st.markdown(f"**{label}**")
            st.metric(label, value, label_visibility="collapsed")
            st.caption(note)


def measure(value, format_spec, unit=""):
    """Format a calculated value, including the case of unavailable data."""
    return format(value, format_spec) + unit if isfinite(value) else "—"


def rank_answer(score, first, second):
    """Explain a Spearman coefficient in terms of the two rankings."""
    if not isfinite(score):
        return "There are too few varying observations to compare the rankings."
    if score == 0:
        return "The rank correlation was zero. There was no overall direction in the rankings."
    direction = "higher" if score > 0 else "lower"
    answer = (
        f"Economies that ranked higher for {first} tended to rank {direction} for {second}. "
        f"The rank correlation was {score:+.2f} on a scale from −1 to +1."
    )
    if abs(score) < 0.30:
        answer += " A score this close to zero indicates a weak link between the two rankings."
    return answer


def gap_answer(start, end, first, last, size):
    """Explain how the P90–P10 gap moved within the fixed group."""
    if size < 2:
        return "The gap comparison requires at least two economies with internet data in every year."
    change = last - first
    return (
        f"Across the same {size} economies, the gap went from {first:.1f} percentage points "
        f"in {start} to {last:.1f} in {end}, a change of {change:+.1f} percentage points."
    )


def overview(panel, counts, end):
    """Summarise the main findings from the three full research samples."""
    pair_count = int(counts.loc[end, "paired"])
    total = int(counts.loc[end, "economies"])
    _, income_scores = prosperity(panel, end)
    changes, growth_scores = growth(panel, START_YEAR, end)
    history, cohort = divide(panel, START_YEAR, end)
    first, last = history.loc[START_YEAR], history.loc[end]
    gap_change = last["p90_p10"] - first["p90_p10"] if len(cohort) >= 2 else float("nan")
    period = f"{START_YEAR}–{end}"

    st.title("How has the digital economy changed?")
    st.write(f"Compare internet use and real GDP per person across World Bank economies from {START_YEAR} to {end}.")

    metrics([
        ("Economies covered", str(pair_count), f"{end} · Both indicators available for {pair_count} of {total} economies"),
        ("Median internet use", measure(last["median"], ".1f", "%"),
         f"{end} · % of population · {len(cohort)} economies with data for all years"),
        ("Median real GDP per capita growth", measure(changes["gdp_growth"].median(), "+.1f", "%"),
         f"{period} · Total growth over the period · {len(changes)} economies"),
        ("Digital divide change", measure(gap_change, "+.1f", " pp"),
         f"{period} · Change in the gap in percentage points · {len(cohort)} economies"),
    ])

    st.header("What did we find?")
    summaries = [
        ("Internet & prosperity", f"**{end} · {pair_count} economies.** "
         + rank_answer(income_scores["spearman"], "internet use", "real GDP per person")),
        ("Adoption & growth", f"**{period} · {len(changes)} economies.** "
         + rank_answer(growth_scores["spearman"], "internet-use gains", "real GDP growth per person")),
        ("The digital divide", gap_answer(START_YEAR, end, first["p90_p10"], last["p90_p10"], len(cohort))),
    ]
    for column, (heading, answer) in zip(st.columns(3, border=True), summaries):
        with column:
            st.subheader(heading)
            st.write(answer)


def prosperity_page(panel, year):
    """Compare internet use and real GDP per person in the common end year."""
    st.title("Do economies with higher internet use have higher incomes?")
    st.write(f"We compare the share of people using the internet with real GDP per person in {year}.")
    sample, scores = prosperity(panel, year)
    rho = scores["spearman"]
    metrics([
        ("Economies analyzed", str(len(sample)), f"{year} · Both indicators available"),
        ("Spearman correlation", measure(rho, "+.2f"), f"{year} · Agreement between the two rankings, from −1 to +1"),
    ])

    st.header("Internet use and income")
    st.write(
        "Each dot represents one economy. The horizontal axis shows the percentage of people who use the internet. "
        "The vertical axis shows real GDP per person in 2015 US dollars. Hover over a dot to see its name and values."
    )
    if sample.empty:
        st.info("This year has no economies with both observations.")
        return
    names = sample.set_index("code")["economy"]
    countries, scale = st.columns([3, 2], vertical_alignment="bottom")
    with countries:
        highlighted = st.multiselect(
            "Highlight economies", names.index, format_func=lambda code: names[code],
            placeholder="Search for Germany, Turkiye, United States, China or another economy",
        )
    with scale:
        log_scale = st.toggle("Use a logarithmic GDP axis", value=True)
    st.caption(
        "On the logarithmic axis, equal distances show equal multiples. "
        "For example, $1,000 to $10,000 spans the same distance as $10,000 to $100,000."
    )
    st.plotly_chart(scatter_figure(sample, "prosperity", log_scale, highlighted), theme=None)

    st.header("What does the result mean?")
    st.write(rank_answer(rho, "internet use", "real GDP per person"))
    st.caption("Factors such as education and infrastructure can influence both internet use and income.")
    with st.expander("Additional correlations"):
        st.write(
            f"Pearson measures how closely the points follow a straight line. The coefficient is "
            f"{measure(scores['pearson'], '+.2f')} using GDP in dollars and "
            f"{measure(scores['log_pearson'], '+.2f')} using log GDP."
        )


def growth_page(panel, end):
    """Compare how internet use and real GDP per person changed at the endpoints."""
    period = f"{START_YEAR}–{end}"
    st.title("Did economies with faster internet adoption grow faster?")
    st.write(f"We compare changes in internet use and real GDP per person from {START_YEAR} to {end}.")
    sample, scores = growth(panel, START_YEAR, end)
    size = len(sample)
    rho = scores["spearman"]
    metrics([
        ("Economies analyzed", str(size), f"{period} · Both indicators at both endpoints"),
        ("Median internet adoption increase", measure(sample["internet_gain"].median(), "+.1f", " pp"),
         f"{period} · Percentage points · {size} economies"),
        ("Median real GDP per capita growth", measure(sample["gdp_growth"].median(), "+.1f", "%"),
         f"{period} · Total growth · {size} economies"),
        ("Spearman correlation", measure(rho, "+.2f"), f"{period} · Rank score from −1 to +1 · {size} economies"),
    ])
    if sample.empty:
        st.info("No economies provide both indicators at both endpoints.")
        return

    st.header("Adoption gains and economic growth")
    st.write(
        f"Each dot represents one economy. Its color shows whether internet use in {START_YEAR} was below 20%, "
        "20% to under 50%, or at least 50%. The horizontal axis shows the gain in internet use. "
        "A rise from 20% to 35% is 15 percentage points. The vertical axis shows percentage growth in "
        "real GDP per person. A rise from $10,000 to $11,500 is 15% growth over the period."
    )
    zoom = st.toggle("Zoom in on the middle 90% of income growth")
    figure = scatter_figure(sample, "growth")
    if zoom:
        # Change only the visible range. The figure, KPIs and bars use the full sample.
        low, high = sample["gdp_growth"].quantile([0.05, 0.95])
        if low < high:
            figure.update_yaxes(range=[low, high])
            st.caption(f"Detail view from {low:.1f}% to {high:.1f}%. All {size} economies still count in the calculations.")
    else:
        highest = sample.loc[sample["gdp_growth"].idxmax()]
        st.caption(
            f"Full range. The highest value is {highest['economy']} at {highest['gdp_growth']:+,.1f}%. "
            "Use the detail view to see where most dots fall."
        )
    st.plotly_chart(figure, theme=None)

    st.header("Median growth by starting internet use")
    st.write(f"Each bar shows the typical total growth for economies in one {START_YEAR} internet-use group.")
    st.plotly_chart(growth_group_figure(sample), theme=None)

    st.header("What does the result mean?")
    st.write(rank_answer(rho, "internet-use gains", "real GDP growth per person"))
    st.caption(
        "Economies with high starting internet use had less room to increase it. "
        "Initial income, investment and economic shocks can also affect growth. The notebook examines starting internet use separately."
    )


def divide_page(panel, end):
    """Compare the spread of adoption across the same economies over time."""
    st.title("Did the digital divide get smaller?")
    st.write(f"We follow the same economies from {START_YEAR} to {end} using internet-use data for every year.")
    summary, cohort = divide(panel, START_YEAR, end)
    size = len(cohort)
    if size < 2:
        st.info("At least two economies with data in every year are needed to measure the gap.")
        return
    first, last = summary.loc[START_YEAR], summary.loc[end]
    change = last["p90_p10"] - first["p90_p10"]
    metrics([
        ("Economies analyzed", str(size), f"{START_YEAR}–{end} · Same economies each year"),
        ("Digital divide change", f"{change:+.1f} pp",
         f"{START_YEAR}–{end} · Change in the 90th–10th percentile gap · {size} economies"),
    ])

    st.header("Internet use over time")
    st.write(
        "The 10th percentile marks the cutoff for the lowest tenth of economies. The median marks the middle. "
        "The 90th percentile marks where the highest tenth begins. The distance between the outside lines is the digital divide measure."
    )
    st.plotly_chart(divide_figure(summary), theme=None)

    st.header(f"{START_YEAR} and {end} side by side")
    # Internet-use levels are percentages. Their differences are percentage points.
    rows = [
        (label, f"{first[key]:.1f}{unit}", f"{last[key]:.1f}{unit}", f"{last[key] - first[key]:+.1f} pp")
        for key, label, unit in [
            ("p10", "10th percentile", "%"), ("median", "Median", "%"),
            ("p90", "90th percentile", "%"), ("p90_p10", "90th–10th percentile gap", " pp"),
        ]
    ]
    st.table(pd.DataFrame(rows, columns=["Measure", str(START_YEAR), str(end), "Change"]).set_index("Measure"))

    st.header("What does the result mean?")
    st.write(gap_answer(START_YEAR, end, first["p90_p10"], last["p90_p10"], size))
    if change != 0:
        st.write(f"By this measure, the divide {'narrowed' if change < 0 else 'widened'} among the economies with complete records.")
    st.caption("The comparison measures differences in internet use between economies. Connection quality, affordability and gaps within economies can differ.")


def methods_page(panel, counts, end, source):
    """Document coverage, sample rules and the meaning of the measurements."""
    st.title("Which data went into the comparison?")
    st.write(
        "The World Bank reports the share of people who use the internet and real GDP per person in 2015 US dollars. "
        "The study includes individual reporting economies, including separately reported territories."
    )
    row = counts.loc[end]
    st.header("Why use this end year?")
    st.write(
        f"We use the latest year through {LAST_YEAR} with both indicators for at least {MIN_COVERAGE:.0%} of economies. "
        "Requiring four in five economies gives broad coverage and leaves room for recent reporting delays. "
        f"In {end}, {int(row['paired'])} of {int(row['economies'])} economies met the data requirement "
        f"({row['paired_share']:.1%}). Missing records can still affect the sample."
    )

    st.header("Why do the sample sizes differ?")
    st.markdown(
        "- **Prosperity** uses both indicators in one year.\n"
        "- **Growth** needs both indicators in the first and last years.\n"
        "- **Digital divide** needs internet-use data in every year and gives each economy equal weight."
    )
    st.caption("The comparisons describe patterns in the data. Establishing causation would require a study that accounts for other explanations.")
    table = counts[["economies", "paired", "internet_missing", "gdp_missing"]].rename(columns={
        "economies": "Economies in scope", "paired": "Both indicators available",
        "internet_missing": "Internet values missing", "gdp_missing": "GDP values missing",
    })
    st.dataframe(table.sort_index(ascending=False))
    st.download_button("Download research CSV", panel.to_csv(index=False), "world_bank.csv", "text/csv")
    st.caption(f"{source} · retrieved {panel['retrieved_on'].iloc[0]}")


def run():
    """Load the snapshot and open the research section selected in the sidebar."""
    st.set_page_config(page_title="Digital Economy Analytics", layout="wide")
    st.html("""
        <style>
            .stMainBlockContainer { padding-top: 3.5rem; }
            [data-testid="stSidebar"] [role="radiogroup"] { gap: .28rem; }
            [data-testid="stSidebar"] [role="radiogroup"] label {
                align-items: center;
                width: 100%;
                padding: .62rem .6rem;
                border: 1px solid transparent;
                border-radius: .55rem;
            }
            [data-testid="stSidebar"] [role="radiogroup"] label:hover { background: #1b3043; }
            [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
                background: #1c3846;
                border-color: #335963;
            }
            [data-testid="stSidebar"] [role="radiogroup"] label p { font-size: .94rem; font-weight: 550; }
        </style>
    """)
    try:
        # The local CSV is small and can be read directly on each interaction.
        panel, source = load_data()
        counts = coverage(panel)
        end = select_end_year(counts)
    except ValueError as error:
        st.error(str(error))
        return

    with st.sidebar:
        st.header("Digital Economy Analytics")
        view = st.radio("Sections", VIEWS, label_visibility="collapsed")
        st.divider()
        st.caption(f"{START_YEAR}–{end} · University of Hohenheim")
        st.markdown(f"[World Bank data documentation]({WORLD_BANK})")

    if view == VIEWS[0]:
        overview(panel, counts, end)
    elif view == VIEWS[1]:
        prosperity_page(panel, end)
    elif view == VIEWS[2]:
        growth_page(panel, end)
    elif view == VIEWS[3]:
        divide_page(panel, end)
    else:
        methods_page(panel, counts, end, source)


if __name__ == "__main__":
    run()
