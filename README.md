# Digital Economy Analytics

**Digitalization and Economic Development: A Data-Driven Cross-Country Analysis Using Python**

Projekt für *Practical Introduction to Programming with Python (1511-501)* an der Universität Hohenheim. Das englische [Notebook](analysis.ipynb) enthält die wissenschaftliche Analyse. Das Streamlit-Dashboard macht dieselben Daten mit Filtern und interaktiven Diagrammen zugänglich.

## Ergebnisse für 2010–2024

- **Internet und Wohlstand.** In 180 Volkswirtschaften war die Rangkorrelation zwischen Internetnutzung und realem BIP pro Kopf 2024 positiv (Spearman ρ = 0,855). Pearson r lag bei 0,477 mit den BIP-Werten und bei 0,843 mit ihrem Logarithmus.
- **Digitalisierung und Wachstum.** Für 176 Volkswirtschaften lagen beide Indikatoren zu beiden Zeitpunkten vor. Der lineare Zusammenhang zwischen Internetzuwachs und realem BIP-Wachstum pro Kopf war nach Anpassung für die anfängliche Internetnutzung schwach (r = 0,172).
- **Digitale Kluft.** Für dieselben 167 Volkswirtschaften stieg die mediane Internetnutzung von 29,9 % auf 82,5 %. Der Abstand zwischen dem 90. und 10. Perzentil sank von 73,7 auf 63,7 Prozentpunkte. Auch der Interquartilsabstand und die Standardabweichung gingen zurück.

## Start unter Windows

Die folgenden Befehle in PowerShell im Projektordner ausführen. Die lokale Python-Umgebung hält die Abhängigkeiten des Projekts zusammen.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

In Chrome [http://127.0.0.1:8501](http://127.0.0.1:8501) öffnen. Solange Streamlit läuft, bleibt der Link auf demselben Rechner erreichbar. Mit **Strg+C** beendest du Streamlit.

Das Notebook öffnest du in einem zweiten Terminal. Wähle in JupyterLab **Run → Run All Cells**, um die Ergebnisse und Diagramme neu zu berechnen.

```powershell
.\.venv\Scripts\python.exe -m jupyterlab analysis.ipynb
```

## Daten abrufen und Tests ausführen

```powershell
.\.venv\Scripts\python.exe main.py --refresh
.\.venv\Scripts\python.exe -m unittest -v
```

Der Abruf benötigt Internet. Notebook und Dashboard können mit der mitgelieferten CSV nach der Installation offline arbeiten. Bei einem fehlgeschlagenen Refresh bleibt die letzte gültige CSV erhalten und wird mit einer sichtbaren Meldung weiterverwendet. `main.py` ohne `--refresh` zeigt die Abdeckung aus dem vorhandenen Datensatz an. Ein neuer Abruf kann die Ergebnisse ändern, wenn die Weltbank ältere Daten revidiert.

Für eine vollständige Notebook-Ausführung aus dem Terminal kannst du zusätzlich folgenden Befehl verwenden. Er schreibt die berechneten Ausgaben direkt ins Notebook.

```powershell
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace analysis.ipynb
```

## Lernhilfe

### Was das Projekt untersucht

Die Anwendung vergleicht Internetnutzung und reales BIP pro Kopf für einzelne Weltbank-Volkswirtschaften. Die Internetnutzung ist der Bevölkerungsanteil in Prozent. Das reale BIP pro Kopf wird in konstanten US-Dollar von 2015 gemessen. Neben Staaten enthält die Weltbank separat erfasste Gebiete. Regionale Summen und Einkommensgruppen werden anhand der Weltbank-Metadaten ausgefiltert. [Internetnutzung](https://data.worldbank.org/indicator/IT.NET.USER.ZS) · [Reales BIP pro Kopf](https://data.worldbank.org/indicator/NY.GDP.PCAP.KD) · [Weltbank-API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api)

### Wo du was findest

| Datei | Aufgabe |
|---|---|
| `main.py` | Daten abrufen, bereinigen, analysieren und Diagramme erzeugen |
| `analysis.ipynb` | Forschungsfragen, Methoden, berechnete Ergebnisse und Diskussion |
| `data/world_bank.csv` | Gespeicherte WDI-Beobachtungen mit Länderkennung, Region, Jahr und Abrufdatum |
| `app.py` | Navigation, Filter und Darstellung der gemeinsamen Analyse |
| `.streamlit/config.toml` | Farben der Streamlit-Oberfläche und Browser-Einstellung |
| `test_main.py` | Automatische Prüfungen für Abruf, Datenauswahl, Berechnung und Offline-Fallback |
| `requirements.txt` | Python-Abhängigkeiten für Analyse, Notebook und Dashboard |
| `AI_USAGE.md` | Offenlegung der KI-Verwendung und Vorlage für deine eigene Reflexion |

### Wie der Python-Code abläuft

1. `load_data()` prüft die vorhandene CSV. Bei einem Refresh oder fehlender gültiger CSV ruft es die Metadaten und beide Datenreihen ab. `fetch_pages()` verwendet das von der API gelieferte Seitenende. Bei einem vorübergehenden HTTP- oder Verbindungsfehler wartet die Funktion kurz und versucht es erneut.
2. `prepare_panel()` erstellt eine Zeile pro Volkswirtschaft und Jahr. Der Schlüssel besteht aus dem dreistelligen Code und dem Jahr. Identische doppelte Beobachtungen werden zusammengefasst. Widersprüche lösen einen Fehler aus. `validate_panel()` prüft unter anderem die erwarteten Spalten, das Jahresraster und die Wertebereiche.
3. `coverage()` zählt pro Jahr die verfügbaren Internet- und BIP-Werte, die fehlenden Werte und die vollständigen Paare. `select_end_year()` wählt das jüngste Jahr, in dem für mindestens 80 % der Volkswirtschaften beide Werte vorliegen.
4. `prosperity()`, `growth()` und `divide()` bilden die Stichproben für die drei Forschungsfragen. `correlations()` berechnet Pearson und Spearman. `scatter_figure()` und `divide_figure()` zeichnen die gemeinsamen Plotly-Diagramme. Das Dashboard ruft die Funktionen mit der ausgewählten Region, den Volkswirtschaften oder Jahren auf.

Der Anwendungscode arbeitet mit Funktionen, Listen, Dictionaries und Tabellen. `AnalysisTests` ist die einzige selbst geschriebene Klasse. Sie bündelt die Tests und richtet ihre Beispieldaten über die Standardbibliothek `unittest` ein.

### Fragen, die in der Vorstellung kommen können

| Frage | Kurze Antwort |
|---|---|
| Warum gibt es mehrere Stichprobengrößen? | Der Querschnitt braucht zwei Werte in einem Jahr. Die Wachstumsanalyse braucht beide Indikatoren zu zwei Zeitpunkten. Für die digitale Kluft muss in jedem Jahr ein Wert zur Internetnutzung vorliegen. |
| Warum eine logarithmische BIP-Achse? | Beim realen BIP pro Kopf gibt es sehr große Unterschiede. Auf der Log-Achse erhalten gleiche Verhältnisse denselben Abstand. So sind auch Punkte mit niedrigeren Einkommen gut erkennbar. |
| Was ist der Unterschied zwischen Pearson und Spearman? | Pearson misst, wie gut zwei Zahlenreihen einem linearen Muster folgen. Spearman berechnet die Korrelation aus ihren Rangplätzen. |
| Was sind 15 Prozentpunkte? | Wenn die Internetnutzung von 20 % auf 35 % steigt, sind das 15 Prozentpunkte. Relativ zum Ausgangswert entspricht der Anstieg 75 %. In dieser Analyse wird die Änderung beim BIP relativ zum Startwert gemessen. |
| Warum das Ausgangsniveau beachten? | Bei bereits 95 % Internetnutzung sind höchstens fünf weitere Prozentpunkte möglich. Die zusätzliche Korrelation betrachtet bei beiden Änderungen den Teil, den ein linearer Zusammenhang mit der Anfangsnutzung offenlässt. |
| Warum dieselben Volkswirtschaften über alle Jahre? | Sonst könnte sich der gemessene Abstand schon dadurch ändern, dass Länder aus der Stichprobe herausfallen. |
| Was sagt eine Korrelation über Ursachen? | Sie beschreibt einen Zusammenhang. Andere Faktoren wie Einkommen, Bildung, staatliche Investitionen oder Infrastruktur könnten beide Größen beeinflussen. |

Die Anforderungen aus der bereitgestellten Projektbeschreibung sind eingearbeitet. Separate Vorlesungsunterlagen lagen bei der Umsetzung nicht vor. Die ausführliche Projektvorgabe wurde laut Brief für den 16. Dezember 2026 angekündigt.
