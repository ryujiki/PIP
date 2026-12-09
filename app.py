"""Present the three research questions using the shared World Bank analysis."""

from math import isfinite

import pandas as pd
import streamlit as st

from main import (
    LAST_YEAR, MIN_COVERAGE, START_YEAR, coverage, divide, divide_figure,
    growth, growth_group_figure, load_data, prosperity, scatter_figure, select_end_year,
)


VIEWS = (
    ("Overview", "Übersicht"),
    ("Internet & prosperity", "Internet und Wohlstand"),
    ("Adoption & growth", "Internet und Wachstum"),
    ("The digital divide", "Die digitale Kluft"),
    ("Methodology & data", "Methodik und Daten"),
)
WORLD_BANK = "https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api"
GERMAN_NUMBER_SEPARATORS = str.maketrans(",.", ".,")
GERMAN_CHART_LABELS = {
    "Internet use (% of population)": "Internetnutzung (% der Bevölkerung)",
    "Real GDP per capita (2015 US$)": "Reales BIP pro Kopf (US-Dollar von 2015)",
    "Internet-use increase (percentage points)": "Zuwachs der Internetnutzung (Prozentpunkte)",
    "Median real GDP per capita growth (%)": "Median des realen BIP-Wachstums pro Kopf (%)",
    "Real GDP per capita growth (%)": "Wachstum des realen BIP pro Kopf (%)",
    "Starting internet use (%)": "Anfängliche Internetnutzung (%)",
    "Starting internet use": "Anfängliche Internetnutzung",
    "Internet use": "Internetnutzung",
    "Below 20%": "Unter 20 %",
    "20% to under 50%": "20 % bis unter 50 %",
    "50% and above": "Ab 50 %",
    "Economies": "Volkswirtschaften",
    "10th percentile": "10. Perzentil",
    "90th percentile": "90. Perzentil",
}


def translate(english, german):
    """Choose the displayed wording for the current browser session."""
    return german if st.session_state.get("language") == "DEU" else english


def show_chart(figure):
    """Translate display labels in the dashboard's charts."""
    if st.session_state.get("language") == "DEU":
        labels = GERMAN_CHART_LABELS
        for axis in (figure.layout.xaxis, figure.layout.yaxis):
            axis.title.text = labels.get(axis.title.text, axis.title.text)
        # The bar chart retains its original category keys and displays German tick labels.
        categories = figure.layout.xaxis.categoryarray
        if categories:
            figure.update_xaxes(tickvals=categories, ticktext=[labels.get(name, name) for name in categories])
        for trace in figure.data:
            trace.name = labels.get(trace.name, trace.name)
            if trace.hovertemplate:
                # Replace specific labels before their shorter versions in the hover text.
                for english, german in labels.items():
                    trace.hovertemplate = trace.hovertemplate.replace(english, german)
        figure.update_layout(separators=",.")
    st.plotly_chart(figure, theme=None)


def metrics(items):
    """Show each headline figure with its unit, period and sample."""
    for column, (label, value, note) in zip(st.columns(len(items), border=True), items):
        with column:
            st.markdown(f"**{label}**")
            st.metric(label, value, label_visibility="collapsed")
            st.caption(note)


def measure(value, format_spec, unit=""):
    """Format a calculated value, including the case of unavailable data."""
    if not isfinite(value):
        return "—"
    formatted = format(value, format_spec)
    return translate(formatted, formatted.translate(GERMAN_NUMBER_SEPARATORS)) + unit


def rank_answer(score, first, second):
    """Explain a Spearman coefficient in terms of the two rankings."""
    if not isfinite(score):
        return translate(
            "There are too few varying observations to compare the rankings.",
            "Es gibt zu wenige unterschiedliche Beobachtungen, um die Rangfolgen zu vergleichen.",
        )
    if score == 0:
        return translate(
            "The rank correlation was zero. There was no overall direction in the rankings.",
            "Die Rangkorrelation war null. Die Rangfolgen zeigten keinen eindeutigen Zusammenhang.",
        )
    direction = translate("higher", "höher") if score > 0 else translate("lower", "niedriger")
    coefficient = measure(score, "+.2f")
    answer = translate(
        f"Economies that ranked higher for {first} tended to rank {direction} for {second}. "
        f"The rank correlation was {coefficient} on a scale from −1 to +1.",
        f"Volkswirtschaften mit einem höheren Rang bei {first} lagen tendenziell {direction} "
        f"im Ranking für {second}. Die Rangkorrelation lag bei {coefficient} auf einer Skala von −1 bis +1.",
    )
    if abs(score) < 0.30:
        answer += translate(
            " A score this close to zero indicates a weak link between the two rankings.",
            " Der Wert liegt nahe null und deutet auf einen schwachen Zusammenhang hin.",
        )
    return answer


def gap_answer(start, end, first, last, size):
    """Explain how the P90–P10 gap moved within the fixed group."""
    if size < 2:
        return translate(
            "The gap comparison requires at least two economies with internet data in every year.",
            "Der Vergleich braucht mindestens zwei Volkswirtschaften mit Daten zur Internetnutzung in jedem Jahr.",
        )
    start_gap, end_gap = measure(first, ".1f"), measure(last, ".1f")
    change = measure(last - first, "+.1f")
    return translate(
        f"Across the same {size} economies, the gap went from {start_gap} percentage points "
        f"in {start} to {end_gap} in {end}, a change of {change} percentage points.",
        f"Bei denselben {size} Volkswirtschaften ging der Abstand von {start_gap} Prozentpunkten "
        f"im Jahr {start} auf {end_gap} im Jahr {end}. Die Veränderung betrug {change} Prozentpunkte.",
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

    st.title(translate("How has the digital economy changed?", "Wie hat sich die digitale Wirtschaft verändert?"))
    st.write(translate(
        f"Compare internet use and real GDP per person across World Bank economies from {START_YEAR} to {end}.",
        f"Ein Vergleich der Internetnutzung und des realen BIP pro Kopf von {START_YEAR} bis {end} anhand von Weltbank-Daten.",
    ))

    metrics([
        (translate("Economies covered", "Erfasste Volkswirtschaften"), str(pair_count), translate(
            f"{end} · Both indicators available for {pair_count} of {total} economies",
            f"{end} · Beide Werte für {pair_count} von {total} Volkswirtschaften verfügbar",
        )),
        (translate("Median internet use", "Median der Internetnutzung"), measure(last["median"], ".1f", "%"), translate(
            f"{end} · % of population · {len(cohort)} economies with data for all years",
            f"{end} · Anteil der Bevölkerung · {len(cohort)} Volkswirtschaften mit Daten für alle Jahre",
        )),
        (translate("Median real GDP per capita growth", "Median des realen BIP-Wachstums pro Kopf"),
         measure(changes["gdp_growth"].median(), "+.1f", "%"), translate(
             f"{period} · Total growth over the period · {len(changes)} economies",
             f"{period} · Gesamtes Wachstum im Zeitraum · {len(changes)} Volkswirtschaften",
         )),
        (translate("Digital divide change", "Veränderung der digitalen Kluft"),
         measure(gap_change, "+.1f", translate(" pp", " Pp.")), translate(
             f"{period} · Change in the gap in percentage points · {len(cohort)} economies",
             f"{period} · Veränderung in Prozentpunkten · {len(cohort)} Volkswirtschaften",
         )),
    ])

    st.header(translate("What did we find?", "Was zeigen die Ergebnisse?"))
    summaries = [
        (translate(*VIEWS[1]), translate(f"**{end} · {pair_count} economies.** ", f"**{end} · {pair_count} Volkswirtschaften.** ")
         + rank_answer(income_scores["spearman"], translate("internet use", "der Internetnutzung"),
                       translate("real GDP per person", "das reale BIP pro Kopf"))),
        (translate(*VIEWS[2]), translate(
            f"**{period} · {len(changes)} economies.** ", f"**{period} · {len(changes)} Volkswirtschaften.** ",
        ) + rank_answer(growth_scores["spearman"], translate("internet-use gains", "dem Zuwachs der Internetnutzung"),
                        translate("real GDP growth per person", "das reale BIP-Wachstum pro Kopf"))),
        (translate(*VIEWS[3]), gap_answer(START_YEAR, end, first["p90_p10"], last["p90_p10"], len(cohort))),
    ]
    for column, (heading, answer) in zip(st.columns(3, border=True), summaries):
        with column:
            st.subheader(heading)
            st.write(answer)


def prosperity_page(panel, year):
    """Compare internet use and real GDP per person in the common end year."""
    st.title(translate(
        "Do economies with higher internet use have higher incomes?",
        "Haben Volkswirtschaften mit höherer Internetnutzung ein höheres BIP pro Kopf?",
    ))
    st.write(translate(
        f"We compare the share of people using the internet with real GDP per person in {year}.",
        f"Für {year} vergleichen wir den Anteil der Internetnutzer mit dem realen BIP pro Kopf.",
    ))
    sample, scores = prosperity(panel, year)
    rho = scores["spearman"]
    metrics([
        (translate("Economies analyzed", "Untersuchte Volkswirtschaften"), str(len(sample)),
         translate(f"{year} · Both indicators available", f"{year} · Beide Indikatoren verfügbar")),
        (translate("Spearman correlation", "Spearman-Korrelation"), measure(rho, "+.2f"), translate(
            f"{year} · Agreement between the two rankings, from −1 to +1",
            f"{year} · Übereinstimmung der beiden Rangfolgen, von −1 bis +1",
        )),
    ])

    st.header(translate("Internet use and income", "Internetnutzung und BIP pro Kopf"))
    st.write(translate(
        "Each dot represents one economy. The horizontal axis shows the percentage of people who use the internet. "
        "The vertical axis shows real GDP per person in 2015 US dollars. Hover over a dot to see its name and values.",
        "Jeder Punkt steht für eine Volkswirtschaft. Die X-Achse zeigt den Anteil der Internetnutzer in Prozent. "
        "Die Y-Achse zeigt das reale BIP pro Kopf in US-Dollar von 2015. Beim Darüberfahren erscheinen Name und Werte.",
    ))
    if sample.empty:
        st.info(translate(
            "This year has no economies with both observations.",
            "Für dieses Jahr hat keine Volkswirtschaft Werte für beide Indikatoren.",
        ))
        return
    names = sample.set_index("code")["economy"]
    countries, scale = st.columns([3, 2], vertical_alignment="bottom")
    with countries:
        highlighted = st.multiselect(
            translate("Highlight economies", "Volkswirtschaften hervorheben"), names.index,
            format_func=lambda code: names[code], key="highlights",
            placeholder=translate(
                "Search for Germany, Turkiye, United States, China or another economy",
                "Weltbank-Ländernamen suchen, z. B. Germany oder China",
            ),
        )
    with scale:
        log_scale = st.toggle(
            translate("Use a logarithmic GDP axis", "Logarithmische BIP-Achse verwenden"), value=True, key="log_scale",
        )
    st.caption(translate(
        "On the logarithmic axis, equal distances show equal multiples. "
        "For example, $1,000 to $10,000 spans the same distance as $10,000 to $100,000.",
        "Auf der logarithmischen Achse stehen gleiche Abstände für gleiche Verhältnisse. "
        "Von 1.000 auf 10.000 US-Dollar ist der Abstand genauso groß wie von 10.000 auf 100.000 US-Dollar.",
    ))
    show_chart(scatter_figure(sample, "prosperity", log_scale, highlighted))

    st.header(translate("What does the result mean?", "Was bedeutet das Ergebnis?"))
    st.write(rank_answer(rho, translate("internet use", "der Internetnutzung"),
                         translate("real GDP per person", "das reale BIP pro Kopf")))
    st.caption(translate(
        "Factors such as education and infrastructure can influence both internet use and income.",
        "Faktoren wie Bildung und Infrastruktur können sowohl die Internetnutzung als auch das Einkommen beeinflussen.",
    ))
    with st.expander(translate("Additional correlations", "Weitere Korrelationen")):
        pearson = measure(scores["pearson"], "+.2f")
        log_pearson = measure(scores["log_pearson"], "+.2f")
        st.write(translate(
            f"Pearson measures how closely the points follow a straight line. The coefficient is "
            f"{pearson} using GDP in dollars and {log_pearson} using log GDP.",
            f"Pearson misst, wie gut sich die Punkte durch eine Gerade beschreiben lassen. "
            f"Der Koeffizient beträgt {pearson} mit dem BIP in US-Dollar und {log_pearson} mit logarithmiertem BIP.",
        ))


def growth_page(panel, end):
    """Compare how internet use and real GDP per person changed at the endpoints."""
    period = f"{START_YEAR}–{end}"
    st.title(translate(
        "Did economies with faster internet adoption grow faster?",
        "Wuchsen Volkswirtschaften mit schnellerer Internetverbreitung stärker?",
    ))
    st.write(translate(
        f"We compare changes in internet use and real GDP per person from {START_YEAR} to {end}.",
        f"Wir vergleichen die Veränderung der Internetnutzung und des realen BIP pro Kopf von {START_YEAR} bis {end}.",
    ))
    sample, scores = growth(panel, START_YEAR, end)
    size = len(sample)
    rho = scores["spearman"]
    metrics([
        (translate("Economies analyzed", "Untersuchte Volkswirtschaften"), str(size),
         translate(f"{period} · Both indicators at both endpoints", f"{period} · Beide Werte für Anfang und Ende")),
        (translate("Median internet adoption increase", "Median des Zuwachses der Internetnutzung"),
         measure(sample["internet_gain"].median(), "+.1f", translate(" pp", " Pp.")), translate(
             f"{period} · Percentage points · {size} economies",
             f"{period} · Prozentpunkte · {size} Volkswirtschaften",
         )),
        (translate("Median real GDP per capita growth", "Median des realen BIP-Wachstums pro Kopf"),
         measure(sample["gdp_growth"].median(), "+.1f", "%"), translate(
             f"{period} · Total growth · {size} economies",
             f"{period} · Gesamtes Wachstum · {size} Volkswirtschaften",
         )),
        (translate("Spearman correlation", "Spearman-Korrelation"), measure(rho, "+.2f"), translate(
            f"{period} · Rank score from −1 to +1 · {size} economies",
            f"{period} · Rangkorrelation von −1 bis +1 · {size} Volkswirtschaften",
        )),
    ])
    if sample.empty:
        st.info(translate(
            "No economies provide both indicators at both endpoints.",
            "Keine Volkswirtschaft hat beide Werte für das Anfangs- und das Endjahr.",
        ))
        return

    st.header(translate("Adoption gains and economic growth", "Zuwachs der Internetnutzung und Wirtschaftswachstum"))
    st.write(translate(
        f"Each dot represents one economy. Its color shows whether internet use in {START_YEAR} was below 20%, "
        "20% to under 50%, or at least 50%. The horizontal axis shows the gain in internet use. "
        "A rise from 20% to 35% is 15 percentage points. The vertical axis shows percentage growth in "
        "real GDP per person. A rise from $10,000 to $11,500 is 15% growth over the period.",
        f"Jeder Punkt steht für eine Volkswirtschaft. Die Farbe zeigt, ob die Internetnutzung {START_YEAR} unter 20 %, "
        "zwischen 20 % und unter 50 % oder bei mindestens 50 % lag. Auf der X-Achse steht der Zuwachs der Internetnutzung. "
        "Ein Anstieg von 20 % auf 35 % entspricht 15 Prozentpunkten. Die Y-Achse zeigt das Wachstum "
        "des realen BIP pro Kopf in Prozent. Ein Anstieg von 10.000 auf 11.500 US-Dollar entspricht 15 % Wachstum.",
    ))
    zoom = st.toggle(
        translate("Zoom in on the middle 90% of income growth", "Mittlere 90 % der Wachstumswerte vergrößern"),
        key="growth_zoom",
    )
    figure = scatter_figure(sample, "growth")
    if zoom:
        # Change only the visible range. The figure, KPIs and bars use the full sample.
        low, high = sample["gdp_growth"].quantile([0.05, 0.95])
        if low < high:
            figure.update_yaxes(range=[low, high])
            low_label, high_label = measure(low, ".1f", "%"), measure(high, ".1f", "%")
            st.caption(translate(
                f"Detail view from {low_label} to {high_label}. All {size} economies still count in the calculations.",
                f"Detailansicht von {low_label} bis {high_label}. Alle {size} Volkswirtschaften fließen in die Berechnung ein.",
            ))
    else:
        highest = sample.loc[sample["gdp_growth"].idxmax()]
        top_growth = measure(highest["gdp_growth"], "+,.1f", "%")
        st.caption(translate(
            f"Full range. The highest value is {highest['economy']} at {top_growth}. "
            "Use the detail view to see where most dots fall.",
            f"Gesamte Spannweite. Den höchsten Wert hat {highest['economy']} mit {top_growth}. "
            "In der Detailansicht liegen die meisten Punkte besser sichtbar auseinander.",
        ))
    show_chart(figure)

    st.header(translate("Median growth by starting internet use", "Median des Wachstums nach anfänglicher Internetnutzung"))
    st.write(translate(
        f"Each bar shows the typical total growth for economies in one {START_YEAR} internet-use group.",
        f"Jeder Balken zeigt das Medianwachstum der Volkswirtschaften in einer Gruppe nach Internetnutzung im Jahr {START_YEAR}.",
    ))
    show_chart(growth_group_figure(sample))

    st.header(translate("What does the result mean?", "Was bedeutet das Ergebnis?"))
    st.write(rank_answer(rho, translate("internet-use gains", "dem Zuwachs der Internetnutzung"),
                         translate("real GDP growth per person", "das reale BIP-Wachstum pro Kopf")))
    st.caption(translate(
        "Economies with high starting internet use had less room to increase it. "
        "Initial income, investment and economic shocks can also affect growth. The notebook examines starting internet use separately.",
        "Bei hoher anfänglicher Internetnutzung war der Spielraum für weitere Zuwächse kleiner. "
        "Ausgangseinkommen, Investitionen und wirtschaftliche Krisen können das Wachstum ebenfalls beeinflussen. "
        "Das Notebook untersucht die anfängliche Internetnutzung gesondert.",
    ))


def divide_page(panel, end):
    """Compare the spread of adoption across the same economies over time."""
    st.title(translate("Did the digital divide get smaller?", "Ist die digitale Kluft kleiner geworden?"))
    st.write(translate(
        f"We follow the same economies from {START_YEAR} to {end} using internet-use data for every year.",
        f"Von {START_YEAR} bis {end} betrachten wir dieselben Volkswirtschaften mit Daten zur Internetnutzung in jedem Jahr.",
    ))
    summary, cohort = divide(panel, START_YEAR, end)
    size = len(cohort)
    if size < 2:
        st.info(translate(
            "At least two economies with data in every year are needed to measure the gap.",
            "Für den Vergleich brauchen wir mindestens zwei Volkswirtschaften mit Daten in jedem Jahr.",
        ))
        return
    first, last = summary.loc[START_YEAR], summary.loc[end]
    change = last["p90_p10"] - first["p90_p10"]
    points = translate(" pp", " Pp.")
    metrics([
        (translate("Economies analyzed", "Untersuchte Volkswirtschaften"), str(size), translate(
            f"{START_YEAR}–{end} · Same economies each year", f"{START_YEAR}–{end} · Jedes Jahr dieselben Volkswirtschaften",
        )),
        (translate("Digital divide change", "Veränderung der digitalen Kluft"), measure(change, "+.1f", points), translate(
            f"{START_YEAR}–{end} · Change in the 90th–10th percentile gap · {size} economies",
            f"{START_YEAR}–{end} · Veränderung des Perzentilabstands · {size} Volkswirtschaften",
        )),
    ])

    st.header(translate("Internet use over time", "Internetnutzung im Zeitverlauf"))
    st.write(translate(
        "The 10th percentile marks the cutoff for the lowest tenth of economies. The median marks the middle. "
        "The 90th percentile marks where the highest tenth begins. The distance between the outside lines is the digital divide measure.",
        "Das 10. Perzentil markiert die Grenze zum unteren Zehntel der Volkswirtschaften. Der Median markiert die Mitte. "
        "Beim 90. Perzentil beginnt das obere Zehntel. Der Abstand zwischen den äußeren Linien misst die digitale Kluft.",
    ))
    show_chart(divide_figure(summary))

    st.header(translate(f"{START_YEAR} and {end} side by side", f"{START_YEAR} und {end} im Vergleich"))
    # Internet-use levels are percentages. Their differences are percentage points.
    rows = [
        (label, measure(first[key], ".1f", unit), measure(last[key], ".1f", unit),
         measure(last[key] - first[key], "+.1f", points))
        for key, label, unit in [
            ("p10", translate("10th percentile", "10. Perzentil"), "%"), ("median", "Median", "%"),
            ("p90", translate("90th percentile", "90. Perzentil"), "%"),
            ("p90_p10", translate("90th–10th percentile gap", "Abstand zwischen dem 90. und 10. Perzentil"), points),
        ]
    ]
    measure_label = translate("Measure", "Kennzahl")
    st.table(pd.DataFrame(rows, columns=[measure_label, str(START_YEAR), str(end),
                                        translate("Change", "Veränderung")]).set_index(measure_label))

    st.header(translate("What does the result mean?", "Was bedeutet das Ergebnis?"))
    st.write(gap_answer(START_YEAR, end, first["p90_p10"], last["p90_p10"], size))
    if change != 0:
        direction = translate("narrowed", "kleiner") if change < 0 else translate("widened", "größer")
        st.write(translate(
            f"By this measure, the divide {direction} among the economies with complete records.",
            f"Nach diesem Maß wurde die digitale Kluft in der untersuchten Gruppe {direction}.",
        ))
    st.caption(translate(
        "The comparison measures differences in internet use between economies. "
        "Connection quality, affordability and gaps within economies can differ.",
        "Der Vergleich misst Unterschiede in der Internetnutzung zwischen Volkswirtschaften. "
        "Verbindungsqualität, Kosten und Unterschiede innerhalb einer Volkswirtschaft können davon abweichen.",
    ))


def methods_page(panel, counts, end, source):
    """Document coverage, sample rules and the meaning of the measurements."""
    st.title(translate("Which data went into the comparison?", "Welche Daten fließen in den Vergleich ein?"))
    st.write(translate(
        "The World Bank reports the share of people who use the internet and real GDP per person in 2015 US dollars. "
        "The study includes individual reporting economies, including separately reported territories.",
        "Die Weltbank erfasst den Anteil der Internetnutzer und das reale BIP pro Kopf in US-Dollar von 2015. "
        "Die Analyse umfasst einzelne Volkswirtschaften, einschließlich separat erfasster Gebiete.",
    ))
    row = counts.loc[end]
    minimum = measure(MIN_COVERAGE, ".0%")
    share = measure(row["paired_share"], ".1%")
    st.header(translate("Why use this end year?", "Warum endet der Vergleich in diesem Jahr?"))
    st.write(translate(
        f"We use the latest year through {LAST_YEAR} with both indicators for at least {minimum} of economies. "
        "Requiring four in five economies gives broad coverage and leaves room for recent reporting delays. "
        f"In {end}, {int(row['paired'])} of {int(row['economies'])} economies met the data requirement "
        f"({share}). Missing records can still affect the sample.",
        f"Wir wählen das jüngste Jahr bis {LAST_YEAR}, für das bei mindestens {minimum} der Volkswirtschaften "
        f"beide Werte vorliegen. So bleibt die Abdeckung auch bei verspäteten Meldungen breit. "
        f"Im Jahr {end} lagen beide Werte für {int(row['paired'])} von {int(row['economies'])} Volkswirtschaften "
        f"vor ({share}). Fehlende Werte können die Stichprobe beeinflussen.",
    ))

    st.header(translate("Why do the sample sizes differ?", "Warum sind die Stichproben unterschiedlich groß?"))
    st.markdown(translate(
        "- **Prosperity** uses both indicators in one year.\n"
        "- **Growth** needs both indicators in the first and last years.\n"
        "- **Digital divide** needs internet-use data in every year and gives each economy equal weight.",
        "- **Wohlstand** braucht beide Indikatoren in einem Jahr.\n"
        "- **Wachstum** braucht beide Indikatoren im Anfangs- und im Endjahr.\n"
        "- **Digitale Kluft** braucht in jedem Jahr Angaben zur Internetnutzung und gewichtet jede Volkswirtschaft gleich.",
    ))
    st.caption(translate(
        "The comparisons describe patterns in the data. Establishing causation would require a study that accounts for other explanations.",
        "Die Vergleiche zeigen Zusammenhänge in den Daten. Für Aussagen über Ursachen müssten weitere Einflussfaktoren untersucht werden.",
    ))
    table = counts[["economies", "paired", "internet_missing", "gdp_missing"]].rename(columns={
        "economies": translate("Economies in scope", "Volkswirtschaften insgesamt"),
        "paired": translate("Both indicators available", "Beide Indikatoren verfügbar"),
        "internet_missing": translate("Internet values missing", "Fehlende Internetwerte"),
        "gdp_missing": translate("GDP values missing", "Fehlende BIP-Werte"),
    })
    table.index.name = translate("year", "Jahr")
    st.dataframe(table.sort_index(ascending=False))
    st.download_button(translate("Download research CSV", "Daten als CSV herunterladen"),
                       panel.to_csv(index=False), "world_bank.csv", "text/csv")
    translated_source = translate(source, {
        "Local snapshot": "Lokaler Datenstand",
        "Local snapshot · refresh failed": "Lokaler Datenstand · Aktualisierung fehlgeschlagen",
        "World Bank API": "Weltbank-API",
    }.get(source, source))
    st.caption(f"{translated_source} · {translate('retrieved', 'abgerufen am')} {panel['retrieved_on'].iloc[0]}")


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
    with st.sidebar:
        st.header("Digital Economy Analytics")
        language = st.segmented_control("Language / Sprache", ["ENG", "DEU"], default="ENG", required=True, key="language")
        label_index = 1 if language == "DEU" else 0
        # A new radio widget shows the translated labels with the same active section.
        view = st.radio(
            translate("Sections", "Abschnitte"), range(len(VIEWS)), format_func=lambda index: VIEWS[index][label_index],
            index=st.session_state.get("active_section", 0), key=f"section_{language}", label_visibility="collapsed",
        )
        st.session_state["active_section"] = view

    try:
        # The local CSV is small and can be read directly on each interaction.
        panel, source = load_data()
        counts = coverage(panel)
        end = select_end_year(counts)
    except ValueError as error:
        st.error(translate(str(error), f"Die Forschungsdaten konnten nicht geladen werden.\n\n{error}"))
        return

    with st.sidebar:
        st.divider()
        st.caption(f"{START_YEAR}–{end} · {translate('University of Hohenheim', 'Universität Hohenheim')}")
        source_label = translate("World Bank data documentation", "Dokumentation der Weltbank-Daten")
        st.markdown(f"[{source_label}]({WORLD_BANK})")

    if view == 0:
        overview(panel, counts, end)
    elif view == 1:
        prosperity_page(panel, end)
    elif view == 2:
        growth_page(panel, end)
    elif view == 3:
        divide_page(panel, end)
    else:
        methods_page(panel, counts, end, source)


if __name__ == "__main__":
    run()
