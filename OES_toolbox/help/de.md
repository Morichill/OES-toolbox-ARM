# OES Toolbox

## Installation und Sprache

- **Windows 11:** Wählen Sie **x64** für 64-Bit-PCs mit Intel oder AMD, **ARM64** für Windows on Arm. Das Setup funktioniert offline, installiert für den aktuellen Benutzer und erstellt Startmenü-Verknüpfungen. Die Deinstallation erfolgt unter **Einstellungen → Apps → Installierte Apps**.
- **macOS:** Wählen Sie Intel oder Apple Silicon. Öffnen Sie das DMG und ziehen Sie OES Toolbox nach „Programme“. Für die vertrauenswürdige Verteilung ist ein von Apple notarisiertes Paket vorgesehen.
- **Linux:** Wählen Sie auf einem kompatiblen Debian-basierten System wie Ubuntu 24.04 `amd64` oder `arm64`. Installieren Sie mit `sudo apt install ./<Dateiname>.deb` und deinstallieren Sie mit `sudo apt remove oes-toolbox`.
- **32-Bit-x86 und -ARM:** Für den aktuellen Qt-6- und Wissenschafts-Stack gibt es keine unterstützten nativen Pakete.

Wählen Sie unter **Ansicht → Sprache** eine Sprache und starten Sie die Anwendung neu. Dieses Handbuch öffnen Sie über **Hilfe → Benutzerhandbuch** oder **F1**.

## Spektren öffnen und darstellen

Öffnen Sie Dateien oder einen Ordner über **Datei**, oder ziehen Sie die Daten in den Dateibaum. Wählen Sie ein Spektrum aus oder klappen Sie eine Datei auf, um einen Scan oder einen Messbereich (ROI) auszuwählen. Im linken Bereich wechseln Sie zwischen ausgewählten und markierten Einträgen. Im Kontextmenü des Diagramms lässt sich der gesamte Bereich wieder anzeigen.

Unterstützt werden Andor SIF/ASC, Avantes RAW8 und Text, Princeton Instruments SPE, Horiba-Exporte, kompatible NetCDF-Daten und Text mit Trennzeichen. In allgemeinen Textdateien steht zuerst die Wellenlänge in nm und danach die Intensität. Nutzen Sie einheitliche Spalten- und Dezimaltrennzeichen.

## Hintergrund und Kalibrierung

Messen Sie Dunkel- oder Referenzspektren mit passenden Aufnahmeparametern und derselben Wellenlängenabtastung. Wählen Sie im Dateibaum **Als Hintergrund verwenden** oder öffnen Sie eine separate Hintergrunddatei. Prüfen Sie die Kurve mit aktiviertem **Hintergrund subtrahieren**. Sättigung und ein unpassender Hintergrund können Linienform und Fläche verfälschen.

Fügen Sie unter **Einstellungen → Intensitätskalibrierung** eine Datei mit Wellenlänge in nm und relativer Spektrometerempfindlichkeit hinzu. Verwenden Sie einen Dezimalpunkt und Tabulator oder Komma als Spaltentrenner. Korrigieren Sie die Instrumentenantwort vor Vergleichen zwischen Wellenlängen. Eine relative Korrektur allein ergibt keine absolute Strahldichte.

## Atomlinien und NIST

Geben Sie unter **Identifikation** beispielsweise `H I, Ar I-III` ein und wählen Sie **Anzeigen**. Römische Ziffern bezeichnen die Ionisationsstufe. NIST-Abfragen benötigen Internetzugang. Gleichen Sie mehrere Linien derselben Spezies ab und berücksichtigen Sie Überlagerungen, Kalibrierfehler und Luft- gegenüber Vakuumwellenlängen. Relative NIST-Intensitäten hängen von der Quelle ab. Das LTG-Spektrum ist eine Modellüberlagerung bei der eingestellten Elektronentemperatur.

[NIST-Hilfe zu Atomlinien](https://physics.nist.gov/PhysRefData/ASD/Html/lineshelp.html)

## Peaks, Bandflächen und Verhältnisse

**Werkzeuge → Spektralpeaks suchen…** findet lokale Maxima in den angezeigten Messungen. Die Prominenz beschreibt die Höhe über der lokalen Umgebung. Die Schwelle ist ein Prozentsatz der Intensitätsspanne je Spektrum. Die Breite wird bei halber Prominenz gemessen und enthält instrumentelle Verbreiterung.

**Werkzeuge → Emissionslinie anpassen…** passt ein Gauß- oder Lorentzprofil zusammen mit einer linearen Basislinie an. Zoomen Sie auf eine isolierte Linie, wählen Sie das Spektrum und prüfen Sie die Grenzen. Auf beiden Seiten sollte Basislinie sichtbar sein. Innerhalb der Halbwertsbreite müssen mindestens drei Messpunkte liegen. Vergleichen Sie die Anpassung mit den Messpunkten und prüfen Sie die Residuen. Die CSV enthält Zentrum, Höhe über der Basislinie, FWHM, Profilfläche im Intervall, Basislinienparameter und RMSE. Die gemessene Breite enthält instrumentelle Verbreiterung.

**Werkzeuge → Spektralbänder integrieren…** integriert Band A über die Wellenlänge in nm. Aktivieren Sie Band B für A/B im selben Spektrum. Verwenden Sie getrennte Fenster mit Abstand zu den Linienflanken. Standardmäßig wird die Gerade zwischen den Intensitäten an den Fensterrändern abgezogen. Die Fläche bleibt vorzeichenbehaftet und hat die Einheit Intensität × nm. Ein leeres Feld bedeutet unvollständige Daten oder bei A/B eine fehlende oder nicht positive Fläche B. Die Tabelle lässt sich als CSV speichern.

Wenn an den Bandgrenzen noch Linienemission sichtbar ist, wählen Sie **Gerade aus seitlichen Kontinuumsfenstern**. Geben Sie die Fensterbreite und den Abstand zur nächsten Bandgrenze in nm an. Das Programm mittelt die Intensität über jedes Fenster und verbindet die Mittelwerte an den Fenstermitten. Wählen Sie auf beiden Seiten Bereiche ohne Spektrallinien. Die Einstellungen gelten getrennt für A und B und werden in der CSV-Datei gespeichert. Bei fehlenden Messdaten in einem Fenster bleibt die entsprechende Fläche leer.

Beispiel: Wählen Sie in einem Argonspektrum zwei isolierte Linien für A und B und verwenden Sie identische Fenster und Basislinienoptionen für alle Aufnahmen. Vergleichen Sie Verhältnisse bei vergleichbarer Antwortkorrektur und Messung. Temperatur und Dichte erfordern zusätzlich ein geprüftes Plasmamodell.

**Werkzeuge → Spektralbänder im Stapel integrieren…** verwendet dieselben Bandgrenzen und Basislinienoptionen für die Dateien direkt im gewählten Ordner. Die Korrekturen des Hauptdiagramms werden dabei nicht angewendet. Die CSV enthält eine Zeile pro Scan mit Datei und Datensatz. `incomplete` kennzeichnet eine nicht berechenbare Fläche, `unreadable` eine Datei ohne lesbare Spektren. Bei einer Fläche B von null oder darunter bleibt A/B leer.

## Molekülbänder und Kontinuum

Unter **Moleküle** können Sie Bänder überlagern und verfügbare Modelle anpassen. Begrenzen Sie den Wellenlängenbereich, setzen Sie das Instrumentenprofil und wählen Sie Startwerte für Rotations- und Schwingungstemperatur. Prüfen Sie Peakpositionen, Hüllkurve und Abweichungen zur Messung. Überlagerungen und ein falsches Instrumentenprofil verzerren die Anpassung.

Unter **Kontinuum** lässt sich ein Schwarzkörperspektrum anpassen. Nutzen Sie einen Abschnitt mit vorwiegend kontinuierlicher Emission und meiden Sie starke Linien oder Sättigung. Prüfen Sie die Auswirkungen von Minimum- und Medianfilter sowie vertikalem Offset. Die Kontinuumstemperatur ist ein Modellparameter und kann von der Elektronen- oder Molekültemperatur abweichen.

## Export, Reproduzierbarkeit und Fehler

Mit **Datei → Daten speichern** sichern Sie Kurven zum späteren Öffnen. **Datei → Exportieren** bietet Daten, Linientabellen und Fit-Ergebnisse. Grafik- und Vektorexport stehen im Diagrammmenü zur Verfügung. Bewahren Sie Rohdaten, Hintergrund, Antwortkurve, Wellenlängenfenster, Modellparameter und Programmversion zusammen auf.

Bei leerem Diagramm prüfen Sie den Auswahlmodus und den Dateibaum. Bei fehlender Bandfläche prüfen Sie Messbereich und Datenlücken. Bei NIST-Fehlern prüfen Sie Spezies und Internetzugang. Melden Sie anhaltende Probleme mit Version, Architektur, Schritten und einer teilbaren Beispieldatei.

[Projektprobleme melden](https://github.com/Morichill/OES-toolbox-ARM/issues)
