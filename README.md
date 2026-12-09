# Digital Economy Analytics

**Digitalization and Economic Development: A Data-Driven Cross-Country Analysis Using Python**

Projekt für *Practical Introduction to Programming with Python (1511-501)* an der Universität Hohenheim. Das englische [Notebook](analysis.ipynb) enthält die wissenschaftliche Analyse. Das Streamlit-Dashboard führt von der Forschungsfrage über die Kennzahlen und Diagramme zur Antwort.

## Kennzahlen für die Präsentation

| Kennzahl | Ergebnis im gespeicherten Datensatz | So kannst du sie erklären |
|---|---|---|
| Economies covered | 180 von 217 im Jahr 2024 | Für 180 Volkswirtschaften liegen im selben Jahr Angaben zur Internetnutzung und zum realen BIP pro Kopf vor. |
| Median internet use | 82,5 % im Jahr 2024 bei 167 Volkswirtschaften | Das ist der mittlere Bevölkerungsanteil mit Internetnutzung in der Gruppe, für die jedes Jahr Daten vorliegen. |
| Median real GDP per capita growth | +25,5 % von 2010 bis 2024 bei 176 Volkswirtschaften | Die Hälfte der Volkswirtschaften mit vollständigen Anfangs- und Endwerten wuchs pro Person um etwa 25,5 % oder weniger, die andere Hälfte um etwa 25,5 % oder mehr. Die Zahl gilt für den gesamten Zeitraum. |
| Digital divide change | −9,9 Prozentpunkte von 2010 bis 2024 bei 167 Volkswirtschaften | Der Abstand zwischen dem Niveau am unteren Zehntel und dem Niveau am oberen Zehntel sank von rund 73,7 auf 63,7 Prozentpunkte. Die Veränderung wird vor dem Runden berechnet. |
| Median internet adoption increase | +40,0 Prozentpunkte von 2010 bis 2024 bei 176 Volkswirtschaften | Für jede Volkswirtschaft wird die Differenz der Internetnutzungsanteile berechnet. Der Median ist der mittlere dieser Zuwächse. |
| Spearman correlation | +0,855 für Wohlstand (2024) und +0,231 für Wachstum (2010–2024) | Spearman vergleicht Rangplätze und hat keine Einheit. +1 steht für dieselbe Reihenfolge, −1 für die umgekehrte Reihenfolge. Der Zusammenhang mit Einkommensniveau ist in diesen Daten deutlich stärker als der Zusammenhang mit Einkommenswachstum. |
| 10. und 90. Perzentil | 2,9 % und 76,5 % im Jahr 2010, 32,0 % und 95,8 % im Jahr 2024 | Das 10. Perzentil markiert die Schwelle für das untere Zehntel der Volkswirtschaften. Das 90. Perzentil markiert die Schwelle zum obersten Zehntel. |

Die drei Forschungsfragen haben eigene Stichproben, weil sie unterschiedliche Beobachtungen benötigen. Die Wohlstandsanalyse braucht beide Indikatoren in einem Jahr. Die Wachstumsanalyse braucht beide Indikatoren am Anfang und Ende. Die Analyse der digitalen Kluft folgt über alle Jahre denselben Volkswirtschaften und braucht dafür jedes Jahr die Internetnutzung.

## Aufbau des Dashboards

- **Startseite.** Vier Kennzahlen mit Einheiten, Zeiträumen und Stichprobengrößen. Darunter stehen die drei aus den Daten berechneten Antworten.
- **Internet und Wohlstand.** Ein Punkt pro Volkswirtschaft, Werte beim Darüberfahren und eine Länderauswahl zum Hervorheben. Für das BIP ist eine logarithmische oder lineare Achse verfügbar. Die Pearson-Werte stehen im aufklappbaren Methodenbereich.
- **Digitalisierung und Wachstum.** Ein Streudiagramm mit drei Gruppen nach anfänglicher Internetnutzung und ein Balkendiagramm mit dem Medianwachstum pro Gruppe. Bei Bedarf vergrößert die Detailansicht den mittleren Bereich der BIP-Wachstumswerte. Guyana liegt bei +579,7 % und zählt auch in der Detailansicht in allen Berechnungen mit. Die für die anfängliche Internetnutzung bereinigte Korrelation (r = 0,172) steht im Notebook.
- **Digitale Kluft.** Drei Linien zeigen das untere Zehntel, den Median und das obere Zehntel. Eine Tabelle vergleicht Anfang, Ende und Veränderung. Interquartilsabstand und Standardabweichung stehen im Notebook.
- **Methodik.** Die Abdeckungstabelle erklärt die Stichproben und die Regeln für fehlende Werte. Der Datenstand ist dokumentiert und die CSV ist abrufbar.

Die Oberfläche verwendet Streamlit-Standardkomponenten mit dem vorhandenen Farbschema. Die Diagramme greifen auf dieselben Analysefunktionen wie das Notebook zurück.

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
| `app.py` | Streamlit-Ansichten, Erklärungen, Diagramme und Länderhervorhebung |
| `.streamlit/config.toml` | Farben der Streamlit-Oberfläche und Browser-Einstellung |
| `test_main.py` | Automatische Prüfungen für Abruf, Datenauswahl, Berechnung und Offline-Fallback |
| `requirements.txt` | Python-Abhängigkeiten für Analyse, Notebook und Dashboard |
| `AI_USAGE.md` | Offenlegung der KI-Verwendung und Vorlage für deine eigene Reflexion |

### Wie der Python-Code abläuft

1. `load_data()` prüft die vorhandene CSV. Bei einem Refresh oder fehlender gültiger CSV ruft es die Metadaten und beide Datenreihen ab. `fetch_pages()` verwendet das von der API gelieferte Seitenende. Bei einem vorübergehenden HTTP- oder Verbindungsfehler wartet die Funktion kurz und versucht es erneut.
2. `prepare_panel()` erstellt eine Zeile pro Volkswirtschaft und Jahr. Der Schlüssel besteht aus dem dreistelligen Code und dem Jahr. Identische doppelte Beobachtungen werden zusammengefasst. Widersprüche lösen einen Fehler aus. `validate_panel()` prüft unter anderem die erwarteten Spalten, das Jahresraster und die Wertebereiche.
3. `coverage()` zählt die verfügbaren Internet- und BIP-Werte, die fehlenden Werte und die vollständigen Paare. `select_end_year()` wählt das jüngste Jahr, in dem mindestens vier von fünf Volkswirtschaften beide Werte melden. Diese Projektregel verbindet eine breite Abdeckung mit möglichst aktuellen Zahlen, weil einzelne Meldungen später vorliegen können. 2024 erfüllen 180 von 217 Volkswirtschaften die Bedingung (82,9 %).
4. `prosperity()`, `growth()` und `divide()` bilden die Stichproben. `correlations()` berechnet Pearson und Spearman. Die Plotly-Funktionen zeichnen Streudiagramme, Linien und den Balkenvergleich. Länderhervorhebung und Detailzoom ändern die Darstellung der gemeinsamen Stichprobe.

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

## Abgabe

Für die Abgabe eignet sich das [ZIP der Projektdateien auf GitHub](https://github.com/ryujiki/PIP/archive/refs/heads/main.zip). Es enthält die versionierten Quellen, den CSV-Datensatz und das ausgeführte Notebook. Die lokale Python-Umgebung, Git-Metadaten, Python-Caches und temporären Dateien gehören nur zur Arbeitsumgebung.

Separate Vorlesungsunterlagen lagen bei der Überarbeitung nicht vor.
