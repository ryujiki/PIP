"""Explore the three World Bank analyses in a local Streamlit dashboard."""

import numpy as np
import streamlit as st

from main import (
    CACHE, LAST_YEAR, MIN_COVERAGE, START_YEAR, coverage, divide, divide_figure,
    growth, load_data, prosperity, scatter_figure, select_end_year,
)


VIEWS = ("Overview", "Internet & prosperity", "Adoption & growth", "The digital divide", "Methodology & data")
WORLD_BANK = "https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api"

# Native Streamlit widgets supply navigation and filters. These styles shape the
# presentation and stay in this file so that the interface is easy to edit.
STYLES = """
<style>
    [data-testid="stHeader"] { background:transparent; }
    [data-testid="stMainMenu"], [data-testid="stAppDeployButton"], [data-testid="stDecoration"] { display:none; }
    [data-testid="stSidebar"] { border-right:1px solid #253a4e; }
    [data-testid="stSidebarContent"] { padding-top:1.75rem; }
    [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-inline:1.15rem; }
    [data-testid="stSidebar"] [role="radiogroup"] { gap:.28rem; }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        padding:.62rem .6rem; border-radius:.55rem; width:100%;
        border:1px solid transparent; align-items:center;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover { background:#1b3043; }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
        background:#1c3846; border-color:#335963; color:#e7fff8;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label p { font-size:.94rem; font-weight:550; }
    .stMainBlockContainer { max-width:1420px; padding:2.55rem clamp(1.05rem,3.2vw,3.3rem) 2rem; }
    .brand { display:flex; gap:.75rem; align-items:center; padding:0 .25rem .4rem; }
    .brand-mark {
        width:2.55rem; height:2.55rem; border:1px solid #477d7f; border-radius:.75rem;
        flex:none; position:relative; background:#174447;
    }
    .brand-mark i {
        position:absolute; bottom:.59rem; width:.21rem; background:#78e7cd; border-radius:1rem;
    }
    .brand-mark i:nth-child(1) { left:.66rem; height:.5rem; }
    .brand-mark i:nth-child(2) { left:1.04rem; height:.8rem; }
    .brand-mark i:nth-child(3) { left:1.42rem; height:1.08rem; }
    .brand strong { display:block; font-size:.99rem; color:#f3fbff; line-height:1.25; }
    .brand small, .sidebar-note { color:#aabed2; font-size:.83rem; }
    .sidebar-note { border-top:1px solid #34485c; margin-top:.8rem; padding:.9rem .25rem 0; line-height:1.6; }
    .sidebar-note a { color:#9fe9d6; }
    .eyebrow {
        margin:0 0 .45rem; color:#286c68; font-size:.8rem; font-weight:700;
        text-transform:uppercase; letter-spacing:.11em;
    }
    .topline {
        display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap;
        gap:.5rem 1rem; margin-bottom:.2rem; color:#41536a; font-size:.91rem; font-weight:600;
    }
    .source {
        display:flex; gap:.45rem; align-items:center; padding:.36rem .68rem; background:#fff;
        border:1px solid #dce5ec; border-radius:2rem; font-size:.82rem;
    }
    .source i { width:.44rem; height:.44rem; border-radius:100%; background:#088474; }
    .hero {
        isolation:isolate; overflow:hidden; position:relative; padding:clamp(1.35rem,3.25vw,2.9rem);
        border-radius:1.18rem; color:#f3fbff; min-height:15rem;
        background:linear-gradient(112deg,#112439 12%,#13304a 57%,#14504f 100%);
        box-shadow:0 12px 25px -20px #163c55;
    }
    .hero::after {
        content:""; position:absolute; z-index:-1; inset:0; opacity:.34;
        background-image:linear-gradient(#8df5e21a 1px,transparent 1px),linear-gradient(90deg,#8df5e21a 1px,transparent 1px);
        background-size:1.5rem 1.5rem; mask-image:linear-gradient(90deg,transparent 35%,#000);
    }
    .hero h1 {
        color:#f7fdff; padding:0; font-size:clamp(2rem,4.35vw,4.1rem); line-height:1.02;
        font-weight:730; letter-spacing:-.06em; margin:.48rem 0 .7rem;
    }
    .hero .eyebrow { color:#8ee9d9; }
    .hero p:last-child { color:#c6dbe8; margin:0; max-width:30rem; font-size:1.02rem; line-height:1.58; }
    .orbit {
        display:block; position:absolute; z-index:-1; pointer-events:none; width:clamp(12rem,27vw,24rem);
        height:clamp(12rem,27vw,24rem); right:3.3%; top:52%; transform:translateY(-50%);
        border:1px solid #8eebd460; border-radius:50%;
        background:repeating-radial-gradient(circle,#86f5d955 0 1px,transparent 1px 29px);
        box-shadow:0 0 55px #4dddc214,inset 0 0 55px #4dddc212;
    }
    .orbit::before {
        position:absolute; content:""; inset:18% -3%; border:1px solid #a1ffe685;
        border-radius:50%; transform:rotate(-28deg);
    }
    .orbit::after {
        position:absolute; content:""; top:41%; left:82%; width:.46rem; height:.46rem;
        border-radius:50%; background:#9cf4df; box-shadow:0 0 1rem #8ef3dd, -5rem 4rem 0 #77caba, -8rem -3rem 0 #9cdeea;
    }
    .metrics { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.8rem; }
    .stat {
        padding:1.05rem 1rem; background:#fff; border:1px solid #dce5ec; border-radius:.8rem;
        box-shadow:0 4px 10px -8px #2c4c6b; min-width:0;
    }
    .stat-label { color:#43566d; font-size:.89rem; font-weight:620; }
    .stat-value { display:block; color:#172f46; font-size:clamp(1.55rem,2.55vw,2.35rem);
        font-weight:720; letter-spacing:-.06em; line-height:1.22; margin:.25rem 0; }
    .stat:nth-child(2) .stat-value { color:#08756b; }
    .stat-note { color:#54677d; font-size:.79rem; }
    .st-key-overview_chart, .st-key-reading, .st-key-detail_chart {
        background:#fff; border-color:#dce5ec !important; border-radius:.88rem !important;
    }
    .st-key-overview_chart, .st-key-detail_chart { padding:.85rem 1rem .15rem !important; }
    .st-key-reading { padding:1.15rem !important; }
    .chart-title h2, .reading h2 {
        margin:0 0 .22rem; padding:0; font-size:1.3rem; line-height:1.23; color:#182f45; letter-spacing:-.025em;
    }
    .chart-title p, .reading p { color:#4e6278; margin:0; line-height:1.5; font-size:.92rem; }
    .reading section { margin:.85rem 0 0; padding:.82rem 0 0; border-top:1px solid #e5ecf2; }
    .reading section strong { color:#172f46; display:block; margin-bottom:.2rem; }
    .detail h1 { font-size:clamp(1.95rem,3.8vw,3rem); color:#172f46; letter-spacing:-.05em; line-height:1.06; padding:0; }
    .detail p:last-child { color:#465b71; margin:0; max-width:52rem; }
    .footer { margin-top:.5rem; padding-top:.7rem; border-top:1px solid #dce5ec;
              color:#4d6277; font-size:.85rem; display:flex; justify-content:space-between; gap:.4rem 1rem; flex-wrap:wrap; }
    .footer a { color:#116b63; font-weight:650; }
    @media(max-width:900px) { .metrics { grid-template-columns:repeat(2,minmax(0,1fr)); } .orbit { opacity:.48; right:-8%; } }
    @media(max-width:570px) { .stMainBlockContainer { padding-top:3rem; } .hero p:last-child { max-width:16rem; }
        .hero { min-height:0; } .stat { padding:.85rem .65rem; } .orbit { right:-38%; } }
</style>
"""


@st.cache_data(show_spinner=False)
def dataset(snapshot_version):
    """Load the snapshot once per file revision for fast widget updates."""
    # Streamlit includes snapshot_version in the cache key.
    return load_data()


def coefficient(value):
    """Format a correlation or mark it unavailable for small or constant samples."""
    return f"{value:+.2f}" if np.isfinite(value) else "—"


def metrics(items):
    """Render a grid of statistic labels, values and sample notes."""
    cards = "".join(
        f'<div class="stat"><div class="stat-label">{label}</div>'
        f'<strong class="stat-value">{value}</strong><div class="stat-note">{note}</div></div>'
        for label, value, note in items
    )
    st.html(f'<div class="metrics">{cards}</div>')


def detail(title, question):
    """Render the title and research question on an analysis page."""
    st.html(f'<div class="detail"><h1>{title}</h1><p>{question}</p></div>')


def show_chart(figure):
    """Show an interactive chart using its shared notebook styles."""
    st.plotly_chart(figure, width="stretch", theme=None, config={"displayModeBar": False})


def overview(panel, end, total):
    """Show the headline measures and the fixed-cohort internet-use trend."""
    paired, prosperity_stats = prosperity(panel, end)
    sample, growth_stats = growth(panel, START_YEAR, end)
    summary, cohort = divide(panel, START_YEAR, end)
    initial, latest = summary.iloc[0], summary.iloc[-1]
    median = f"{latest['median']:.1f}%" if len(cohort) else "—"
    change = f"{latest['median'] - initial['median']:+.1f} pp" if len(cohort) else "Unavailable"

    st.html(f"""
        <div class="hero">
            <span class="orbit" aria-hidden="true"></span>
            <p class="eyebrow">World Development Indicators · {START_YEAR}–{end}</p>
            <h1>The digital economy<br>in data</h1>
            <p>Explore how internet adoption, real income and the digital divide have changed across economies.</p>
        </div>
    """)
    metrics([
        ("Paired economies", str(len(paired)), f"{end} · of {total} in the selection"),
        ("Median internet use", median, f"{change} since {START_YEAR}" if len(cohort) else "No complete cohort"),
        ("Prosperity correlation", coefficient(prosperity_stats["spearman"]), f"Spearman ρ · {end}"),
        ("Growth correlation", coefficient(growth_stats["adjusted_pearson"]), f"Baseline-adjusted r · n = {len(sample)}"),
    ])

    chart, reading = st.columns([1.9, 1], gap="medium")
    with chart:
        with st.container(border=True, key="overview_chart"):
            st.html(f"""
                <div class="chart-title"><h2>Internet adoption over time</h2>
                <p>Median and percentile band for the same {len(cohort)} economies.</p></div>
            """)
            if len(cohort):
                show_chart(divide_figure(summary))
            else:
                st.info("This selection has no economies with internet data for every year.")
    with reading:
        with st.container(border=True, key="reading"):
            gap = (
                f"The 90th–10th percentile gap went from {initial['p90_p10']:.1f} to {latest['p90_p10']:.1f} percentage points."
                if len(cohort) >= 2 else "At least two complete economies are needed to compare the digital divide."
            )
            st.html(f"""
                <div class="reading">
                    <p class="eyebrow">Research questions</p>
                    <h2>What the data shows</h2>
                    <section><strong>Internet &amp; prosperity</strong><p>Compare internet use and real GDP per capita across economies in {end}.</p></section>
                    <section><strong>Adoption &amp; growth</strong><p>Compare changes in internet use and income, with an adjustment for starting internet use.</p></section>
                    <section><strong>The digital divide</strong><p>{gap}</p></section>
                </div>
            """)


def prosperity_page(panel, end):
    """Display the cross-sectional correlation and switchable GDP axis."""
    detail("Internet & prosperity", "How is internet adoption associated with economic prosperity across countries?")
    year_col, scale_col = st.columns(2)
    with year_col:
        year = st.selectbox("Observation year", range(end, START_YEAR - 1, -1))
    with scale_col:
        scale = st.radio("GDP axis", ["Log scale", "Linear scale"], horizontal=True)
    pairs, stats = prosperity(panel, year)
    metrics([
        ("Paired economies", str(len(pairs)), "Complete observations"),
        ("Pearson r", coefficient(stats["pearson"]), "Real GDP per capita"),
        ("Pearson r", coefficient(stats["log_pearson"]), "Log real GDP per capita"),
        ("Spearman ρ", coefficient(stats["spearman"]), "Rank correlation"),
    ])
    with st.container(border=True, key="detail_chart"):
        st.html(f'<div class="chart-title"><h2>Internet use and income in {year}</h2><p>One point represents one economy.</p></div>')
        if pairs.empty:
            st.info("No economies in this selection have both indicators for this year.")
        else:
            show_chart(scatter_figure(pairs, "prosperity", log_scale=scale == "Log scale"))
    st.caption("The logarithmic scale shows proportional differences in income. The correlations describe cross-sectional associations.")


def growth_page(panel, end):
    """Display endpoint changes and the adjustment for initial internet use."""
    detail("Adoption & growth", "Have countries with faster digital adoption experienced stronger economic growth?")
    start, finish = st.slider("Endpoint years", START_YEAR, end, (START_YEAR, end), key="growth_years")
    if start == finish:
        st.info("Choose two different years to calculate a change.")
        return
    sample, stats = growth(panel, start, finish)
    metrics([
        ("Complete economies", str(len(sample)), "Both indicators at both endpoints"),
        ("Pearson r", coefficient(stats["pearson"]), "Raw association"),
        ("Spearman ρ", coefficient(stats["spearman"]), "Rank correlation"),
        ("Adjusted Pearson r", coefficient(stats["adjusted_pearson"]), "Adjusts for initial internet use"),
    ])
    with st.container(border=True, key="detail_chart"):
        st.html(f'<div class="chart-title"><h2>Adoption and income growth, {start}–{finish}</h2><p>Colors show internet use at the starting year.</p></div>')
        if sample.empty:
            st.info("No economies in this selection have complete data for both endpoints.")
        else:
            show_chart(scatter_figure(sample, "growth"))
    st.caption("Internet-use change is measured in percentage points. Income growth is the percentage change in real GDP per capita.")


def divide_page(panel, end):
    """Show annual internet adoption and dispersion on a fixed cohort."""
    detail("The digital divide", f"Has the gap in internet use across countries narrowed since {START_YEAR}?")
    start, finish = st.slider("Years in the comparison", START_YEAR, end, (START_YEAR, end), key="divide_years")
    if start == finish:
        st.info("Choose a range of at least two years to compare the divide.")
        return
    summary, cohort = divide(panel, start, finish)
    if len(cohort) < 2:
        st.info("At least two economies with internet data in every selected year are needed to measure dispersion.")
        return
    initial, latest = summary.iloc[0], summary.iloc[-1]
    metrics([
        ("Fixed cohort", str(len(cohort)), "Internet data in every year"),
        ("90th–10th percentile gap", f"{latest['p90_p10']:.1f} pp", f"{initial['p90_p10']:.1f} pp in {start}"),
        ("Interquartile range", f"{latest['iqr']:.1f} pp", f"{initial['iqr']:.1f} pp in {start}"),
        ("Standard deviation", f"{latest['std']:.1f} pp", f"{initial['std']:.1f} pp in {start}"),
    ])
    spread, distribution = st.tabs(["Dispersion", "Internet-use distribution"])
    with spread:
        show_chart(divide_figure(summary, distribution=False))
    with distribution:
        show_chart(divide_figure(summary))
    st.caption("Changing the period or economy selection can change cohort membership. Each economy has equal weight.")


def methods_page(panel, counts, end, source):
    """Explain how the global research sample and missing values were handled."""
    detail("Methodology & data", "Indicators, coverage and inclusion rules for the World Bank sample.")
    row = counts.loc[end]
    metrics([
        ("Economies in scope", str(panel["code"].nunique()), "World Bank non-aggregate entries"),
        ("Paired coverage", f"{row['paired_share']:.1%}", f"End-year selection · {end}"),
        ("Internet values missing", str(int(row["internet_missing"])), str(end)),
        ("GDP values missing", str(int(row["gdp_missing"])), str(end)),
    ])
    st.markdown(f"""
**Coverage rule.** The analysis ends in {end}, the latest year through {LAST_YEAR}
with both indicators available for at least {MIN_COVERAGE:.0%} of economies.

**Samples.** The prosperity analysis uses paired observations in one year. Growth
requires both indicators at both endpoints. The divide uses the same economies
in every year of the selected period. Missing values are left blank in the source
and omitted from the relevant sample.

**Interpretation.** These are equally weighted, descriptive comparisons between
economies. The growth adjustment accounts for initial internet use through a
linear fit. Income, institutions, infrastructure and other factors may also
shape both adoption and growth.
    """)
    table = counts.rename(columns={
        "economies": "Economies", "internet": "Internet observed", "gdp": "GDP observed",
        "paired": "Both observed", "internet_missing": "Internet missing", "gdp_missing": "GDP missing",
        "paired_share": "Paired coverage",
    })
    table["Paired coverage"] = table["Paired coverage"].map("{:.1%}".format)
    st.dataframe(table.sort_index(ascending=False), width="stretch")
    st.download_button("Download research CSV", panel.to_csv(index=False), "world_bank.csv", "text/csv")
    st.caption(f"{source} · retrieved {panel['retrieved_on'].iloc[0]}")


def run():
    """Load the data and display the selected dashboard view."""
    st.set_page_config(page_title="Digital Economy Analytics", page_icon="📊", layout="wide",
                       initial_sidebar_state="auto")
    st.html(STYLES)
    try:
        panel, source = dataset(CACHE.stat().st_mtime_ns if CACHE.exists() else None)
        counts = coverage(panel)
        end = select_end_year(counts)
    except ValueError as error:
        st.error(str(error))
        st.stop()

    with st.sidebar:
        st.html("""
            <div class="brand"><span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>
              <span><strong>Digital Economy<br>Analytics</strong><small>Cross-country study</small></span></div>
        """)
        view = st.radio("Sections", VIEWS, label_visibility="collapsed")
        selected = panel
        if view != VIEWS[4]:
            with st.expander("Economy filters"):
                region = st.selectbox("World Bank region", ["All regions", *sorted(panel["region"].unique())])
                if region != "All regions":
                    selected = selected.loc[selected["region"].eq(region)]
                names = selected.drop_duplicates("code").set_index("code")["economy"]
                codes = st.multiselect("Economies", names.index, format_func=lambda code: names[code],
                                       placeholder="All economies in scope", key=f"economies_{region}")
                if codes:
                    selected = selected.loc[selected["code"].isin(codes)]
            count = selected["code"].nunique()
            unit = "economy" if count == 1 else "economies"
            st.caption(f"{count} {unit} in scope")
        st.html(f'<div class="sidebar-note">University of Hohenheim<br><a href="{WORLD_BANK}" target="_blank" rel="noopener">World Bank API documentation</a></div>')

    st.html(f'<div class="topline"><span>{view}</span><span class="source"><i></i>{source}</span></div>')
    if view == VIEWS[0]:
        overview(selected, end, selected["code"].nunique())
    elif view == VIEWS[1]:
        prosperity_page(selected, end)
    elif view == VIEWS[2]:
        growth_page(selected, end)
    elif view == VIEWS[3]:
        divide_page(selected, end)
    else:
        methods_page(panel, counts, end, source)
    st.html(f"""
        <footer class="footer"><span>World Development Indicators · {START_YEAR}–{end}</span>
        <span><a href="{WORLD_BANK}" target="_blank" rel="noopener">World Bank</a> · Retrieved {panel['retrieved_on'].iloc[0]}</span></footer>
    """)


if __name__ == "__main__":
    run()
