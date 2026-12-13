# Testkonzept – TicTacTest

Modul 450 – TicTacToe-Projekt

> Abschnitte 1–10 beschreiben die vorhandene Konsolenanwendung und ihre Tests;
> historische Messergebnisse sind mit ihrem damaligen Stand bezeichnet.
> Abschnitte 11–18 beschreiben die Umgebungsprüfungen und Regeln für die
> Promotion. Deployment und `environmentTest` sind lokal umgesetzt.
> Die AWS- und GitHub-Nachweise und die manuelle Abnahme stehen aus.

## 1. Einleitung

### 1.0 Dokumentstand und Verantwortung
Version: **1.3**, Stand: **09.12.2026**.
Projektverantwortung und Pflege: **Timeo Lutz (`timeo2342`)**.
Fachlicher Review gemäss Unterrichtsauftrag: **`bernedom`**, nach Einladung im PR.
Die CI übernimmt die automatisierte Ausführung; die Freigabe bleibt beim
Projektverantwortlichen. Ein dokumentierter Prüfablauf bedeutet nicht, dass
ein externer Review oder eine Abgabe bereits stattgefunden hat.

| Version | Datum | Änderung |
| --- | --- | --- |
| 1.1 | 30.09.2026 | Bestehende Fassung mit Konsolen-, Property- und E2E-Tests, Coverage und Mutationstests |
| 1.2 | 02.12.2026 | Geplante Tests je Umgebung, Promotion-Gates, Freigabe, Rückweisung, Hotfix-/Rollback-Prüfung und Kapazitätsplan ergänzt; historische Release-Aussage aktualisiert |
| 1.3 | 09.12.2026 | Pipeline-Zuordnung der Gates, separate Umgebungsprüfungen und Abnahmeablauf ergänzt |

### 1.1 Zweck
Dieses Testkonzept beschreibt die Teststrategie, die Teststruktur und die
konkreten Testziele des TicTacToe-Projekts. Es dient als Übersicht darüber, was
getestet wird und wie die Tests organisiert sind.

### 1.2 Testgegenstand
Getestet wird die Spiellogik der Klasse `TicTacToeMain`
(`src/main/java/ch/bbw/m450/tictactoe/`), insbesondere:
- `isWin(Stone[] board, Stone color)` – Erkennung einer Gewinnstellung
- `play(TicTacToePlayer x, TicTacToePlayer o)` – vollständiger Spielablauf
- `toString(Stone[])` und `main(String[])` – Ausgabe und Konsoleneinstieg
- GreedyPlayer, HumanPlayer und PerfectPlayer – Zugwahl und Eingabe
- `Stone.opponent()` – Farbwechsel

## 2. Teststrategie

### 2.1 Testart
Unit-Tests prüfen Gewinnerkennung, Darstellung, Farbwechsel und Zugwahl.
Integrationstests prüfen Spieler und Spielschleife mit vorbereiteten Eingaben;
JUnit Pioneer stellt Ein-/Ausgabestreams bereit. Property-Tests mit jqwik
ergänzen einzelne Beispiele durch generierte Daten. Der perfekte Spieler
wird für beide Farben gegen alle legalen gegnerischen Zugfolgen geprüft.
PITest verändert Produktionscode, um die Fehlererkennung der Tests zu messen.
Die separate E2E-Suite startet `main` mit dem echten HumanPlayer und GreedyPlayer,
liest vorbereitete Konsoleneingaben und prüft die Ausgabe bis zum Resultat oder
zum erwarteten Fehler. Es werden dabei keine Spieler durch Test-Doubles ersetzt.
Der Release-Workflow führt einen System-Smoke-Test des gebauten und anschließend
erneut heruntergeladenen JARs aus. Manuelle Terminalbedienung bleibt ergänzend.

### 2.2 Verwendete Werkzeuge (IST)
| Werkzeug | Version | Zweck |
|----------|---------|-------|
| JUnit (Jupiter) | 5.14.4 | Test-Framework, Testausführung |
| AssertJ | 3.27.7 | Fluent Assertions |
| JUnit Pioneer | 2.3.0 | StdIn/StdOut-Tests |
| jqwik | 1.10.1 | Zusätzliche Property-Test-Engine |
| JaCoCo | 0.8.14 | Coverage-Grenze und Reports |
| PITest / Gradle-Plugin / JUnit-Bridge | 1.30.0 / 1.19.0 / 1.2.3 | Mutation Testing |
| Gradle (Wrapper) | 9.1.0 | Build und Testausführung (`./gradlew test`) |
| GitHub Actions | – | Qualitäts-CI bei Branch-Pushes und PRs; zusätzlicher Container-Job für `main` |

Konfiguriert in `build.gradle` (`useJUnitPlatform()`), CI in
`.github/workflows/coverage.yml` und `.github/workflows/gradle.yml`.

### 2.3 Testausführung
- Lokal: `./gradlew test` oder über die IDE (IntelliJ)
- Nur E2E: `./gradlew e2eTest` (Windows: `.\gradlew.bat e2eTest`)
- Qualitätsprüfung: `./gradlew check pitest`
- CI: Qualitätsreports bei Branch-Pushes und PRs; zusätzlicher Container-Job
  bei Push und Pull Request auf `main` (Java 25, Temurin)

## 3. Teststruktur

Alle Tests und Helper liegen unter `src/test/java/ch/bbw/m450/tictactoe/`.

| Datei | Aufgabe |
|-------|---------|
| `TicTacToeFixtures` | `boardOf`, `emptyBoard`, geskriptete Spieler und Argument-Provider; frische Boards/Spieler pro Test |
| `TicTacToeMainTest` | Alle Gewinnlinien für beide Farben, unvollständige Linien, Siege, Draw, ungültige Züge, Board-Kopierschutz und Darstellung |
| `HumanPlayerTest` | Pioneer-Ein-/Ausgabe, mehrere Eingabezeilen, Fehlerverhalten, vollständiger `main`-Aufruf |
| `TicTacToeE2ETest` | Eigener Task: vollständige Konsolenspiele, ungültige/böswillige Eingaben, EOF und zeitbegrenzte Lastfälle |
| `GreedyPlayerTest` | Erstes freies Feld einschließlich Index 8, volles Board und Unverändertheit |
| `StoneTest` | Beide Farbwechsel und Rückkehr zur Ausgangsfarbe |
| `PerfectPlayerTest` | Sofortige Siege/Blocks, Determinismus, Board-Isolation und alle legalen Gegnerzugfolgen |
| `BoardProperties` | 1.000 generierte Boards mit festem Seed und unabhängiger geometrischer Gewinnerkennung |

Parameterized Tests verwenden `@MethodSource`, `@EnumSource`, `@ValueSource`
und `@CsvSource`. Eine zentrale Gewinnlinienliste wird für beide Farben und
Negativfälle wiederverwendet. Pioneer richtet Ein-/Ausgabestreams pro Test ein
und räumt sie wieder auf. Es gibt keine global zwischen Tests geteilten Boards.
Die bisherigen reinen Dummy-Assertions werden durch fachliche Tests ersetzt.
Jupiter und jqwik laufen gemeinsam in `test`; der Tag `e2e` wird dort ausgeschlossen
und ausschließlich in `e2eTest` ausgeführt. `check` verlangt beide Tasks.
JaCoCo führt beide Ausführungsdateien zusammen; der abschließende Report von
`test` startet dafür bei Bedarf auch den E2E-Task.
PITest verwendet die deterministischen Jupiter-Klassen mit dem Muster `*Test`,
ausgenommen `TicTacToeE2ETest`. Die Lastfälle werden nicht für jeden Mutanten wiederholt.

## 4. Testziele und Testfälle

Testziele sind nummeriert und den konkreten Testfällen zugeordnet.

| Ziel | Testfälle in `TESTS.md` | Überprüfbare Anforderung |
|------|------------------------|------------------------|
| Z1: Gewinnerkennung | T1.1–T1.3 | Alle acht Linien für beide Farben; fehlende/falsche Steine und leere/Draw-Boards sind kein Sieg |
| Z2: Spielablauf | T2.1–T2.4 | CROSS/CIRCLE gewinnen, Draw nach neun Zügen, Sieg am letzten Zug hat Vorrang |
| Z3: Ungültige Spielzüge und Isolation | T3.1–T3.4 | Identische Spieler, -1/9 und belegte Felder werden abgelehnt; Spieler können das echte Board nicht verändern |
| Z4: Ein-/Ausgabe | T4.1–T4.9 | Boarddarstellung, gepufferte Züge, verständliche Wiederholung ungültiger Eingaben und EOF |
| Z5: Einfache Spieler und Farben | T5.1–T5.3 | Greedy wählt das erste freie Feld; volles Board wirft Fehler; `opponent` wechselt die Farbe |
| Z6: Perfekter Spieler | T6.1–T6.6 | Nie verlieren bei legalen Gegnerzügen, direkte Siege/Blocks, deterministisch und ohne Seiteneffekte |
| Z7: Generierte Daten | T7.1 | Gewinnerkennung stimmt für 1.000 Boards mit unabhängigem Oracle überein |
| Z8: Qualitäts- und Release-Gates | T8.1–T8.4 | Feste Branch-Grenze, kein PR-Coverage-Rückgang, Mutation-Grenze und startbares Release-JAR |
| Z9: Konsolen-E2E | E1–E13 in Abschnitt 10 | Alle Spielausgänge, Fehler- und Lastfälle, eigene Ausführung und Test-first-Korrektur |

## 5. Testfälle im Detail (GIVEN-WHEN-THEN)

Die GIVEN-WHEN-THEN-Beschreibungen und konkreten Methodennamen stehen in
[`TESTS.md`](TESTS.md). Die IDs sind den oben nummerierten Testzielen zugeordnet.

## 6. Abgrenzung (nicht getestet)

Aktuell nicht durch Tests abgedeckt (IST-Zustand):
- Interaktive Terminalbedienung (HumanPlayer wird mit vorbereiteten Eingaben getestet)
- Ungültige Board-Grössen ausserhalb der Helper-Prüfung
- Umfassende Leistungs-/Lasttests, grafische UI und externe Persistenz; begrenzte Eingabelastfälle sind in Abschnitt 10 beschrieben
- Browser-/WebSocket-Bedienung, echte AWS-Netzwerkregeln, Dienstneustart und Cloud-Deployment; Prüfplan dazu ab Abschnitt 11, noch ohne Ausführungsnachweis

## 7. Testorganisation und Ablauf

| Zeitpunkt | Zuständigkeit | Tätigkeit |
|-----------|---------------|-----------|
| Bei jeder Änderung | Entwickler | Betroffene Tests lokal ausführen und vor dem Commit `check` starten |
| Bei jedem Branch-Push / PR | GitHub Actions | Tests, Coverage und PITest ausführen; Reports archivieren |
| Beim Öffnen/Aktualisieren eines PR auf `main` | PR Coverage Gate | Line Coverage von aktuellem `main` und PR-Head neu messen und vergleichen |
| Vor dem Merge | Projektverantwortlicher / Reviewer | Diff und Reports prüfen; Review gemäss Unterrichtsauftrag anfragen |
| Vor einem Release-Tag | Projektverantwortlicher | Changelog, Version, grünen Build und vollständigen Stand auf `main` sicherstellen |
| Nach einem Release-Tag | Release-Workflow | JAR bauen, starten, veröffentlichen, erneut herunterladen und starten |
| Zur Abgabe | Projektverantwortlicher | Private Bereitstellung, Reviewer-Zugriff und PR-Link in Teams sicherstellen |

Die Planung ist ereignisgesteuert; persönliche Abgabetermine werden über Teams
geführt und nicht aus den Datumsangaben der Unterrichtsunterlagen abgeleitet.

## 8. Bestehens-, Abbruch- und Wiederaufnahmekriterien

- Ein Test besteht nur, wenn alle Assertions erfüllt sind. Nicht erwartete
  Exceptions und fehlgeschlagene Assertions sind Fehler.
- `check` verlangt mindestens **90 % Branch-Coverage** über alle
  Produktionsklassen. Es gibt keine ausgenommenen Klassen, um die Quote zu erhöhen.
- Das PR-Gate verlangt, dass die **Line Coverage** nicht unter der des aktuellen
  `main` liegt. Der Vergleich erfolgt ohne Rundung; Darstellung und Grenzwert
  sind bewusst getrennt.
- Mutationsergebnisse werden zusätzlich ausgewertet; die konfigurierte
  Mindestquote beträgt **80 %**. Überlebende oder nicht abgedeckte
  Mutanten sind konkrete Hinweise auf verbleibende Testlücken.
- Bei Compilerfehlern, fehlender Laufzeit, fehlgeschlagenen Tests/Gates oder
  ungültigen Reportdaten wird die betroffene Pipeline abgebrochen, nicht als
  bestanden gewertet. Ein nachfolgender Release darf dann nicht entstehen.
- Nach einer Korrektur wird der betroffene Lauf erneut vollständig ausgeführt.
  Ein absichtlich fehlschlagender Demonstrationstest gehört nicht dauerhaft auf `main`.

## 9. Umgebung, Nachweise und verbleibende Risiken

Java 25, Gradle Wrapper 9.1.0 und die in `build.gradle` festgelegten Bibliotheken
bilden die lokale Umgebung. Der DevContainer verwendet Alpine/Temurin und den
Benutzer `dev` (1000:1000); der Container-CI-Job benötigt intern Root-Schreibrechte.
Weitere Qualitäts- und Release-Jobs verwenden Ubuntu mit Temurin 25.
Es werden keine Mockingframeworks eingesetzt.

Nachweise sind die JUnit-XML-Ergebnisse, HTML-Testberichte, JaCoCo-HTML/XML,
PITest-HTML/XML und die GitHub-Job-Zusammenfassungen. Berichte liegen unter
`build/reports/` und `build/test-results/` sowie als Actions-Artefakte.
Sie gelten jeweils nur für den zugehörigen Commit und Lauf.

Hohe Coverage beweist keine Fehlerfreiheit. Der erschöpfende Gegnerbaum des
PerfectPlayer prüft legale Züge; beliebige beschädigte oder bereits widersprüchliche
Boards sind kein unterstützter Spieleingang. Terminaldarstellung und
Docker-/GitHub-Berechtigungen hängen zusätzlich von der jeweiligen Umgebung ab.

## 10. E2E-Auftrag vom 30.09.2026

### 10.1 Umfang und Durchführung

`TicTacToeE2ETest` verwendet JUnit Pioneer `@StdIo`/`StdOut`; bei generierten
Eingaben wird innerhalb dieses Fixtures ein Pioneer-`StdIn` eingesetzt.
Die Erweiterung stellt die ursprünglichen Streams nach jedem Fall wieder her.
Die Tests laufen seriell und starten die echte `main`-Methode, keine Shell.
Der zusätzliche JAR-Smoke-Test des Release-Workflows bleibt unabhängig erhalten.

Alle E2E-Fälle haben `@Timeout(10)` mit separatem Ausführungsthread.
Der Gradle-Task hat zusätzlich ein Zwei-Minuten-Limit als äußere Absicherung.
Die Fälle mit großen Eingaben bleiben bewusst endlich, damit bei einer
Regression nicht absichtlich unbegrenzter Speicher verbraucht wird.

### 10.2 Testfälle: erwartetes und tatsächliches Verhalten

Lokaler Stand nach der Eingabeverbesserung am 30.09.2026: 30 E2E-Ausführungen erfolgreich,
keine Fehler, keine übersprungenen Fälle. Die tatsächlichen Ergebnisse stammen
aus `build/test-results/e2eTest/`, nicht aus einem behaupteten neuen GitHub-Lauf.

| ID | Eingabe / Fall | Erwartetes Verhalten | Tatsächliches Verhalten |
|----|----------------|----------------------|-------------------------|
| E1 | `0, 2, 4, 6` | X gewinnt; Endbrett `XOXOXOX..`; vier Aufforderungen | Entspricht Erwartung |
| E2 | `8, 7, 3` | O gewinnt; Endbrett `OOOX...XX`; drei Aufforderungen | Entspricht Erwartung |
| E3 | `1, 3, 4, 6, 8` | Draw; volles Endbrett `OXOXXOXOX`; fünf Aufforderungen | Zunächst Endbrett fehlend; nach Test-first-Korrektur korrekt |
| E4 | Leerzeile, Text, Leerzeichen, Dezimalzahl, Überlauf (8 Varianten), danach Siegfolge | Fehlermeldung, erneute Eingabe ohne Zugverlust, danach X-Sieg | Entspricht Erwartung |
| E5 | `-1`, `9`, Integer-Minimum/-Maximum, danach Siegfolge | Bereichsmeldung, keine Brettänderung durch ungültigen Zug, danach X-Sieg | Entspricht Erwartung |
| E6 | `0, 1, 0, 2, 4, 6`: beide belegten Farben erneut wählen | Zwei Belegungsmeldungen; gleicher Spieler bleibt am Zug und gewinnt | Entspricht Erwartung |
| E7 | Shell-/HTML-/SQL-artiger Text, NUL, ANSI-Steuerfolge, Pfadtext (7 Varianten), danach Siegfolge | Fehlermeldung ohne Echo des Inputs auf stdout, danach X-Sieg | Entspricht Erwartung |
| E8 | EOF sofort bzw. nach erstem Spielerzug (2 Fälle) | `NoSuchElementException`; kein Endlosschleifen-Retry, kein erfundenes Ergebnis | Entspricht Erwartung |
| E9 | 1.048.576 Ziffern, danach Siegfolge | Fehlermeldung und X-Sieg innerhalb von 10 s; Ausgabe unter 4.096 Zeichen | Entspricht Erwartung |
| E10 | 1.000 ungültige Zeilen, danach Siegfolge | Iterative Wiederholung ohne Stacküberlauf; X-Sieg innerhalb von 10 s, Ausgabe unter 512.000 Zeichen | Entspricht Erwartung |
| E11 | X-Sieg mit danach angehängter ungültiger Eingabe | Spiel endet beim Sieg; zusätzliche Eingabe wird nicht verarbeitet | Entspricht Erwartung |
| E12 | Siegfolge mit Leerzeichen und Tabs um Zahlen | X-Sieg ohne Fehlermeldungen | Entspricht Erwartung |
| E13 | Text und Position 9, danach EOF | Zwei Meldungen, dann `NoSuchElementException`, kein endloser Retry | Entspricht Erwartung |

Der HumanPlayer prüft seine Eingabe und fragt bei ungültigen Eingaben im selben
Zug erneut nach. Die Spielschleife behält ihre Prüfungen für ungültige Züge
anderer Spieler bei. EOF wird nicht als gewöhnlicher Eingabefehler wiederholt.
Die End-to-End-Prüfungen ersetzen keinen Nachweis gegen beliebige
Denial-of-Service-Angriffe: Eine unbegrenzt lange Eingabe kann weiterhin Speicher
binden, und ein offener Eingabestream ohne Daten/EOF wartet auf Benutzereingabe.
Eine endlose Folge ungültiger Zeilen kann entsprechend viele Meldungen erzeugen.
Die Test-Timeouts sind keine neuen Produktionslimits. Diese Risiken bleiben
ausdrücklich dokumentiert; Fuzzing und die weiteren Zusatzaufträge sind optional
und werden nicht als umgesetzt ausgewiesen.

### 10.3 Gefundener Fehler und Test-first-Nachweis

**E2E-01: Letzter Zug bei Unentschieden nicht sichtbar.**
Die Spielschleife zeigte das Brett vor jeder menschlichen Eingabe und bei
Siegen am Ende. Bei Draw gab sie nur `it's a draw!` aus. Dadurch blieb im
zuletzt sichtbaren Brett Feld 8 frei, obwohl der letzte Zug bereits gespielt war.

**Rotphase:** Zuerst wurde `main_drawShowsTheFinalBoardAndResult` hinzugefügt
und ohne Produktionsänderung ausgeführt:
`.\gradlew.bat e2eTest --tests "*TicTacToeE2ETest.main_drawShowsTheFinalBoardAndResult"`.
Ergebnis: ein ausgeführter, fehlgeschlagener Test. Erwartet war das volle
Endbrett plus Draw-Meldung; tatsächlich fehlte das Endbrett.

**Korrektur:** Der Draw-Zweig gibt jetzt wie der Sieg-Zweig `toString(board)`
vor dem Resultat aus. Die bestehende Integrationsassertion wurde entsprechend
angepasst; diese erste Korrektur änderte keine Zugregeln und kein Eingabeverhalten.

**Grünphase:** Derselbe E2E-Fall und anschließend die komplette E2E-Suite
bestehen. Der gemeinsame Lauf `check e2eTest pitest` war vor der separaten Eingabeverbesserung erfolgreich:
150 bisherige Testausführungen plus 28 separate E2E-Ausführungen,
94/94 Branches, 69/70 Zeilen und 75/75 getötete Mutanten.

**Separate Eingabeverbesserung:** Verständliche Wiederholungen für ungültige
Zahlen und belegte Felder sind anschließend im Branch `feat/friendly-console-input`
ergänzt worden. Dieser baut auf `feat/console-e2e` auf und aktualisiert die
E2E-Erwartungen auf das neue Verhalten. Der lokale gemeinsame Lauf besteht mit
154 Unit-/Property-Ausführungen und 30 E2E-Ausführungen, 100/100 Branches,
81/82 Zeilen und 83/83 getöteten Mutanten.

### 10.4 CI und Veröffentlichung

Qualitäts-CI und DevContainer-CI rufen `e2eTest` ausdrücklich auf; `check`
bindet den Task ebenfalls ein. Der Release-Workflow verlangt ihn vor einem
zukünftigen Release. Die vorhandenen Artifact-Schritte archivieren auch
`build/reports/tests/e2eTest/` und `build/test-results/e2eTest/`.
Die gemeinsame Coverage-Auswertung bleibt an den bisherigen Reportpfaden,
sodass PR-Vergleich und Coverage-Zeitreihe kompatibel bleiben.

Die damalige Erweiterung ist inzwischen im lokalen `main` enthalten und im
Changelog unter Version 1.0.5 vom 18.10.2026 beschrieben. Die Branch-Beschreibung
in Abschnitt 10.3 dokumentiert ihre Entstehung. Ein neuer Testlauf oder eine
neue Veröffentlichung wird durch diese Dokumentationsänderung nicht behauptet.

## 11. Tests je Umgebung

Die Umgebungsmatrix, Ressourcen und Versionsszenarien stehen im
[Umgebungskonzept](docs/environments.md). Hier werden nur die Prüfaufgaben
zugeordnet. Der Browser-Smoke und die Umgebungsprüfungen sind im lokalen
Workflow eingebunden. Die Läufe im Learner Lab werden separat belegt.

| Umgebung / Phase | Prüfungen und Testdaten | Ausführung / Verantwortung / Werkzeug | Bewusst nicht vorgesehen und Grund |
| --- | --- | --- | --- |
| Lokal / Dev | Unit-, Integrations-, Property- und Konsolen-E2E-Tests; feste Spielzüge, Randwerte, generierte Boards. Geplant: Browser-Konsole lokal mit unverändertem Release-JAR, getrennten Origins und zwei Sitzungen | Entwickler; automatisiert mit Gradle/JUnit/jqwik, gezielt PIT; Browser-Bedienung zunächst manuell | Keine Aussage über AWS-Netzwerk oder Cloud-Kapazität, weil diese Umgebung sie nicht abbildet |
| CI vor Merge | Alle bestehenden Tests, Coverage, PIT; PR-Line-Coverage-Vergleich. Beim Release zusätzlich gebautes und heruntergeladenes JAR starten | GitHub Actions; Reports je Commit/Lauf. Reviewer beurteilt Diff und Ergebnis | Keine fachliche Abnahme, kein dauerhaftes Staging; heutige E2E-Tests rufen `main` im Testprozess auf, keinen Browser |
| Staging vor Promotion | Geplant: Release-Prüfsummen, Browser-Spiele, Eingabefehler, Sitzungsisolation, WebSocket-Verbindung, Runtime-Konfiguration, HTTP-Versionen, Neustart, selektives Deployment, Rollback-Probe sowie Kapazitätstest. Nur synthetische Spiele | Tester und Betrieb; zunächst Checkliste und Protokoll, später Browser-Automation, HTTP-Prüfung und k6. PO/Beta-Tester nehmen Verständlichkeit ab | Keine echten Nutzerdaten. Keine ungeprüften destruktiven Versuche während einer anderen laufenden Abnahme |
| Prod nach Deployment | Geplant: HTTP-/Versionsprüfung und ein kurzes synthetisches Spiel in eigener Sitzung; Logs auf neue Startfehler prüfen | Betrieb; begrenzter automatischer Smoke-Test, anschliessend Sichtkontrolle und Ergebnisprotokoll | Keine komplette PIT-/Property-Suite, Lasttests oder Fehlersimulationen auf dem laufenden Dienst: vorher in CI/Staging prüfen, Nutzer nicht stören |

Die Tests decken unterschiedliche Ebenen ab: viele schnelle Unit-Tests an der
Basis, Integration von Spielschleife und Spielern darüber sowie wenige komplette
Spielabläufe. Property-Tests ergänzen die Basis mit vielen Eingaben. Die bisherigen
Konsolen-E2E-Tests decken die Anwendungsein-/ausgabe ab; erst geplante Browser-E2E-
Tests würden zusätzlich Frontend, ttyd und Netzwerk verbinden. Manuelle
Benutzbarkeitstests sind eine fachliche Ergänzung, keine Voraussetzung dafür,
einen Test als E2E zu bezeichnen.

**Mindestens drei Fehler, die heute trotz grüner CI möglich bleiben:**

1. Falsche Security Group, Elastic-IP-Zuordnung oder Frontend-URL: Das JAR funktioniert, aber der Browser erreicht die Konsole nicht. In Staging von einem externen Client prüfen.
2. Falsche Origin-/WebSocket-/Iframe-Konfiguration: Die Seite lädt, doch Eingaben kommen nicht an oder eine Verbindung wird blockiert. Im Browser mit den tatsächlichen Frontend-/Backend-URLs und Eingaben prüfen; CORS und WebSocket-Origin-Regeln getrennt beachten.
3. Falsche Rechte, Pfade oder Laufzeit im systemd-Dienst: Temurin in CI funktioniert, Corretto auf EC2 oder der Dienstbenutzer startet das JAR nicht. Dienststatus, Neustart und vollständiges Spiel auf der Ziel-Laufzeit prüfen.
4. Falsches Frontend-Bereinigungsverhalten: Neue Dateien werden geladen, alte Assets bleiben oder `config.js` wird überschrieben. Zwei Versionen gezielt nacheinander ausliefern und Inhalte/Versionen vergleichen.

Das sind noch keine nachgewiesenen Fehler des Projekts. Sie begründen die
zusätzlichen Tests. Es gibt heute keine Datenbank: Testspiele benötigen keinen
Produktionsdaten-Export. Logs dürfen keine Zugangsdaten enthalten; bei einer
späteren Rangliste sind getrennte synthetische Daten und das Aufräumen von
Smoke-Test-Einträgen vorzusehen.

## 12. Zusätzliche Testziele und geplante Fälle

Z16 und Z17 bezeichnen die implementierten Umgebungsprüfungen. Die übrigen
Fälle ergänzen die Smoke-Checks um fachliche und betriebliche Prüfspezifikationen.

| Ziel | Prüffälle | Erwartetes Ergebnis / Nachweis |
| --- | --- | --- |
| Z10 – Browserbedienung und Isolation | WEB-01: X-Sieg, O-Sieg und Remis; WEB-02: Text, -1, 9 und belegtes Feld, danach gültiger Zug; WEB-03: zwei Tabs mit unterschiedlichen Spielen und neues Spiel nach Ende | Alle Abläufe enden korrekt; ungültige Eingaben verbrauchen keinen Zug; Tabs teilen kein Brett. Protokoll mit Browser, URL, Manifest und Ergebnis |
| Z11 – Reproduzierbarer Betrieb | OPS-01: HTTP-Versionen/Prüfsummen; OPS-02: Dienst- und Instanzneustart; OPS-03: Neuaufbau mit anschliessendem manuellen Artefaktdeployment | Identische ausgewählte Versionen laufen nach Neustart wieder, Frontend-Konfiguration bleibt gültig. Dienst-/Versionsprotokoll; Neuaufbau darf nur die gewählte Umgebung betreffen |
| Z12 – Korrekte Deployment-Auswahl | DEP-01: nur Backend; DEP-02: nur Frontend; DEP-03: beides; DEP-04: main ohne Tag; DEP-05: abgelehntes Zwischenrelease; DEP-06: Teilfehler und Wiederholung; RB-01: Rückfall auf freigegebenen Stand | Nur nötige Komponenten ändern sich, DEP-04 deployt nichts. Prod vergleicht mit eigenem Ist-Stand; fehlgeschlagener Mischstand wird gesperrt. Logs und Vorher-/Nachher-Manifeste |
| Z13 – Fachliche Nutzbarkeit | UAT-01: zwei vom Code unabhängige Personen spielen je drei Spiele in 15 Minuten; UAT-02: Regeln/Feldwahl/Fehlermeldung erklären | Beide können den ersten gültigen Zug ohne mündliche Hilfe innerhalb 60 Sekunden machen und Spiele beenden. PO beurteilt Rückmeldungen und bestätigt das Unterrichtsziel; offene Missverständnisse dokumentieren |
| Z14 – Begrenzte Kapazität | CAP-01: Lastprofil aus Abschnitt 17; CAP-02: zusätzliche Sitzung über der freigegebenen Grenze | Drei parallele Spiele erfüllen Zeit-/Stabilitätskriterien. Zusätzliche Sitzung wird verständlich abgewiesen, bestehende Spiele bleiben nutzbar. Messprotokoll statt Schätzung als Freigabenachweis |
| Z15 – Öffentliche Auslieferung und Zugriffsschutz | SEC-01: gültiges HTTPS für Frontend und Konsole; SEC-02: nur Spielstart, kein Shellzugriff; SEC-03: öffentliche Konfiguration ohne Secrets, Adminzugang beschränkt | Keine Mixed-Content-Blockade, kein beliebiger Befehl aus der Konsole ausführbar, kein geheimer Wert im Frontend/Log. Dokumentierte Konfigurationsprüfung und Browser-Test |
| Z16 – Konfiguration je Umgebung | ENV-01: eigene Konsole; ENV-02: Staging-Banner | `config.js` muss korrekte Zielwerte und Banner liefern |
| Z17 – Prod-Zugriff und Fehlerdetails | ENV-03: TCP/22 geschlossen; ENV-04: HTTPS und keine Diagnose-Route | Socket- und HTTP-Prüfung, in Staging übersprungen |

Zeitvorgaben und Teilnehmerzahlen sind bewusst gewählte Projektziele, keine
bereits gemessenen Ergebnisse oder Garantie für alle Geräte und Netzwerke.

## 13. Quality Gates

Die letzte Spalte ordnet jedes Gate der technischen Prüfung oder der
organisatorischen Freigabe zu. Die [Deployment-Anleitung](docs/deployment.md)
beschreibt die Einrichtung und die offenen Nachweise.

| Gate / Übergang | Messbare Kriterien und Zielbezug | Prüfung / Verantwortliche | Nachweis und Fehlerfolge | Stand | Umsetzung in der Pipeline |
| --- | --- | --- | --- | --- | --- |
| G1 – Änderung nach main | Tests grün, keine unerwarteten Auslassungen, Branch-Coverage ≥ 90 %, PIT ≥ 80 %, PR-Line-Coverage ≥ aktuellem main, Review. Z1–Z9 | CI und Reviewer | Tests, Reports und Review am PR-Stand | Bestehende CI | Technisch: `coverage.yml`, `coverage-gate.yml`, `gradle.yml` und Branch-Regeln. Organisatorisch: inhaltlicher Review |
| G2 – main nach Release | Valides Tag, Commit ist Vorfahr von origin/main, gültiger Changelog, `check e2eTest pitest jar`, JAR-Spiel und bytegleiche Release-Downloads. Z8/Z9 | Release-Workflow, Entwickler kontrolliert Ergebnis | Release-Lauf, Artefakte und Smoke-Logs | Lokal umgesetzt | Technisch: Job `release` in `release.yml`. Organisatorisch: geprüften Commit taggen und G1-Nachweise zuordnen |
| G3 – Release nach Staging | Eindeutiger Kandidat, SHA-256, gültige Zielwerte und Credentials, selektives Deployment, Versionsprobe binnen 120 s, Konsolenspiel binnen 30 s und Umgebungsprüfungen. Z10–Z12, Z16–Z17 | Deploy-Job, Betrieb kontrolliert | Receipt, Smoke-Log und JUnit-Report. Fehler sperren den neuen Zielstand | Lokal umgesetzt | Technisch: `deploy-staging` ruft `deploy.yml` auf. `apply`, `smoke`, WebSocket-Spiel, `environmentTest` und `record` |
| G4 – Staging nach Prod | V1–V6, keine kritischen/hohen offenen Fehler, mittlere nur mit Ausnahme, Freigabe innerhalb 24 h, Rollback-Ziel geprüft, unveränderte Artefakte, G3-Prüfungen gegen Prod. Z10–Z17 | Tester/Betrieb verifizieren, PO und unabhängiger Reviewer entscheiden | Abnahmeprotokoll, Commit, Manifest, Konfigurationshash und Prod-Receipt | Workflow lokal, Environment-Schutz und Abnahmen offen | Technisch: `preflight`, Schutz des Environments `prod` und erneute Prüfung in `deploy.py`. Organisatorisch: fachliche und betriebliche Abnahme V2–V6 |

**Vorhandene Auslöser:** `coverage.yml` führt bei Branch-Pushes und Pull Requests
`check e2eTest pitest` aus. `gradle.yml` prüft bei Push auf main und PR auf main
im DevContainer `check e2eTest`. `coverage-gate.yml` vergleicht bei PR auf main
die Line-Coverage. Der Release-Workflow läuft bei Tags `v*`, nicht bei jedem
Push auf main. `check` enthält bereits `e2eTest` und die Branch-Coverage-Prüfung;
PIT ist ein zusätzlicher Task. `jacocoTestReport` erzeugt einen Bericht und
führt durch seine Abhängigkeiten Tests aus; es ist für sich kein Freigabe-Gate.

Für Line-Coverage gibt es **keinen festen Mindestprozentsatz**, sondern die
Regel «nicht schlechter als main». Die 90 % gelten für **Branch-Coverage**.
Nach Änderung des PR-Heads oder von main sind passende aktuelle Nachweise
erforderlich. Keine Quote darf für einen dringenden Hotfix stillschweigend
gesenkt werden. Ein manueller Deployment-Auftrag muss dieselben Freigaberegeln
einhalten wie der automatische Weg.

## 14. Fehlerklassen und Ausnahmen

| Klasse | Beispiel bei TicTacTest | Folge |
| --- | --- | --- |
| Kritisch | Shellzugriff statt Spiel, offengelegte AWS-Secrets, Ausfall aller Spiele | Sofort stoppen bzw. Incident behandeln; keine Promotion |
| Hoch | Falsche Gewinnerkennung, nicht bedienbare Konsole, gemeinsame Spielzustände zweier Tabs, falsches Artefakt installiert | Keine Promotion; Korrektur und betroffene Regressionstests erforderlich |
| Mittel | Irreführende Anleitung, Funktion nur in einem zugesagten Browser fehlerhaft | Grundsätzlich beheben; Ausnahme nur mit PO und Betrieb, dokumentiertem Risiko, begrenztem Umfang und Behebungsdatum |
| Niedrig | Rein kosmetischer Abstand ohne Einfluss auf Bedienung | Als bekanntes Problem erfassen; PO kann Freigabe ausdrücklich bestätigen |

Ein automatisches Gate bleibt bei Nichterfüllung rot. Eine Ausnahme für einen
mittleren fachlichen Mangel macht keine fehlgeschlagenen Tests, falschen
Prüfsummen, Zugangsschutz- oder Versionsprüfungen gültig. Das Behebungsdatum
muss konkret im Freigabeprotokoll stehen; «später» genügt nicht. Änderungen an
Anforderungen und Schwellwerten sind eigene nachvollziehbare Entscheidungen
mit Review, kein Umgehen eines einzelnen fehlgeschlagenen Laufs.

## 15. Verifikation, Validierung und Freigabe

Verifikation prüft, ob die festgelegten Anforderungen technisch erfüllt sind.
Validierung prüft mit Nutzern/PO, ob die Anwendung den beabsichtigten Zweck
verständlich erfüllt. Eine hohe Testabdeckung ersetzt die zweite Frage nicht.

### 15.1 Rollen

Für ein Team mit fünf bis acht Personen werden die Rollen so verteilt:
Entwickler implementieren und ergänzen Tests; ein anderer Entwickler führt
Code-Review aus; Tester planen und protokollieren unabhängige Prüfungen; Betrieb
verantwortet Umgebung, Deployment und Rückfall; der PO entscheidet über
fachliche Eignung; Beta-Tester geben Rückmeldung aus Nutzersicht. Rollen dürfen
kombiniert werden, aber Autor und unabhängiger Freigebender einer Änderung
sollen unterschiedliche Personen sein.

Im aktuellen Einzelprojekt übernimmt Timeo die Entwicklung und Vorbereitung
der technischen Prüfung. Eine allein ausgefüllte Probecheckliste ist **keine
unabhängige Prod-Freigabe**. Dafür muss eine Lehr-/Partnerperson tatsächlich
prüfen und mit Namen bestätigen; bis dahin bleibt G4 offen. Es wird weder eine
bereits erfolgte Einladung noch ein bestandener Review vorausgesetzt.

### 15.2 Prüfliste für G4

| ID / Art | Kriterium | Wer / Nachweis |
| --- | --- | --- |
| V1 – Verifikation | CI und Release-Lauf für den Kandidaten erfolgreich; SHA-256 aller Komponenten stimmt; keine unerwarteten übersprungenen Pflichtprüfungen | Tester prüft Runs, Manifest und Reports |
| V2 – Verifikation | WEB-01–03, OPS-01–02, zutreffende DEP-Fälle und SEC-01–03 bestanden; vor erster Prod-Freigabe zusätzlich Neuaufbau/Isolation und alle DEP-Fälle einschliesslich Ablehnung/Teilfehler nachgewiesen | Tester/Betrieb, Browser-/Dienst-/Deployment-Protokoll |
| V3 – Verifikation | CAP-01/02 für die Zielgrösse bestanden; Ergebnis darf nur bei unveränderter Laufzeit, Sitzungsgrenze und relevanten Komponenten übernommen werden, sonst erneut messen | Betrieb, Messdaten und Konfigurationsvergleich |
| V4 – Verifikation | Freigegebenes kompatibles Rollback-Manifest verfügbar; beim Erstdeployment ohne Vorgängerversion stattdessen freigegebener Abschalt-/Wartungsplan. RB-01 bzw. dieser Erst-Rückfallplan vor erster Promotion und bei Änderung des Mechanismus geprüft | Betrieb, Rollback-Protokoll und Wiederherstellungscheck |
| V5 – Validierung | UAT-01/02 erfolgreich; PO bestätigt verständliche Regeln, Feldwahl und Fehlermeldung. Beide Testpersonen kommen ohne Hilfestellung durch die definierten Abläufe; Rückmeldungen sind beurteilt | Zwei Beta-Tester und PO, namentliches Abnahmeprotokoll |
| V6 – Gemeinsame Freigabe | Kein kritischer/hoher Fehler, mittlere Ausnahmen gültig; Ziel, Manifest, Konfiguration, Zeitpunkt und zuständige Personen eindeutig; unabhängiger Review bestätigt | PO und unabhängiger Reviewer, Freigabevermerk; Betrieb bestätigt Ziel |

**Gültigkeit:** Die Freigabe gilt maximal 24 Stunden und nur für das bezeichnete
Manifest mit den geprüften Konfigurations-/Infrastrukturversionen. Das ist eine
gewählte Projektregel. Bei neuer Binärdatei, relevanter Konfigurationsänderung,
neuem Fehlbefund oder abgelaufener Frist werden die betroffenen Prüfungen und
die Freigabe erneuert. Unterschiedliche umgebungsspezifische URLs sind erlaubt,
müssen jedoch als erwartete Zielwerte geprüft sein. Ein alter Bericht darf
nicht kommentarlos an einen neuen Kandidaten gehängt werden.

Ein Freigabeprotokoll enthält Kandidat und Commit, Komponentenmanifest mit
Prüfsummen, Konfigurationsstand je Ziel, URLs, Datum, Prüfer, alle Fall-/Run-
Referenzen, offene Fehler, begründete Ausnahmen, Rollback-Ziel und Entscheidung.
Es wird dauerhaft versioniert bzw. in geschützter Protokollablage aufbewahrt;
kurzlebige Actions-Artefakte allein genügen dafür nicht. Secrets gehören nicht
in diese Nachweise. Eine solche Ablage ist noch einzurichten.

### 15.3 Rückweisung und Interessenkonflikte

Ein abgelehnter Kandidat erhält eine dauerhafte Sperrkennzeichnung mit Grund,
betroffenen Komponenten und Nachweisen. Er darf auch über einen manuellen Job
nicht nach Prod gelangen. Korrektur erfolgt mit neuer Version und neuer
Abnahme; Release-Tags und veröffentlichte Assets werden nicht überschrieben.
Ein neuer Kandidat mit unveränderter fehlerhafter Komponente bleibt gesperrt,
solange der Ablehnungsgrund nicht behoben oder fachlich nachvollziehbar neu
beurteilt ist. Der frühere Entscheid bleibt in der Historie erhalten.

Sind alle technischen Tests grün, aber Beta-Tester verstehen die Feldwahl nicht,
liegt ein Validierungsproblem vor. Der PO entscheidet über die Anforderung und
Korrektur; ein für die zugesagte Bedienbarkeit wesentlicher Mangel blockiert die
Freigabe. Ein hoher Termindruck oder eine gute Coverage hebt das nicht auf.

## 16. Rollback und Wiederaufnahme

Versionswahl und Hotfix-Zweig sind im
[Umgebungskonzept, Szenarien C/D](docs/environments.md#c-hotfix-bei-belegtem-staging-und-weiterentwickeltem-main)
beschrieben. Hier gelten folgende Prüf- und Entscheidungsregeln:

- Ein Hotfix startet bei der tatsächlich produktiven Version, erhält einen Regressionstest für den Fehler und durchläuft G1–G4. Die Rückübernahme in main und den nächsten Kandidaten wird ebenfalls getestet; Staging-Abnahmen, die dafür unterbrochen wurden, werden erneuert.
- Vor Promotion muss ein zuvor freigegebenes, kompatibles Rückfallziel mit erreichbaren Artefakten und Konfiguration feststehen. Beim ersten Deployment ohne Vorgängerversion ist der sichere Rückfall die dokumentierte Abschaltung/Wartungsseite; noch nicht freigegebene Versionen sind keine Ersatzlösung.
- Bei kritischem Prod-Vorfall darf Betrieb den **vorab freigegebenen Rückfallplan** ausführen und informiert den PO. Ohne einen solchen Plan braucht es eine explizite Entscheidung des PO/Betriebs; kein blindes Durchprobieren alter Tags. Im Einzelprojekt muss diese Zuständigkeit vor einer tatsächlichen Prod-Nutzung geklärt sein.
- Nach Rückfall gelten erneut HTTP-Versionen binnen 120 Sekunden und ein erfolgreiches Spiel binnen 30 Sekunden. Bei weiterem Fehler Betrieb stoppen/isolieren und Ursache klären; kein Erfolgseintrag für einen unklaren Mischstand.
- Vorfall, verlorene Sitzungen, gewählte Version, Prüfergebnisse und neuer tatsächlicher Zielstand werden protokolliert. Eine Korrektur darf erst nach neuer Abnahme weiterlaufen. Bei späterer Persistenz sind Datenkompatibilität und Restore zusätzlich verpflichtend.

## 17. Kapazitätsanforderung und Lasttestplan

**Noch keine Messung:** Es ist weder ein Lasttest implementiert noch eine
Cloud-Kapazität nachgewiesen. Die folgende Anforderung und Rechnung sind
prüfbare Planungsannahmen.

### 17.1 Anforderung und Ressourcenbudget

Auf einer `t3.micro` mit 1 GiB RAM sollen **drei gleichzeitig aktive Spiele**
zehn Minuten lang ohne unerwarteten Verbindungsabbruch, OOM oder Dienstneustart
möglich sein. Bei warmer Instanz und der dokumentierten Testverbindung muss
der erste Eingabeprompt für mindestens 95 % der neuen Sitzungen binnen
**2 Sekunden** sichtbar sein. Innerhalb des Lastziels sind keine fehlgeschlagenen
Spielabläufe erlaubt. Nach Spielende/Disconnect muss der zugehörige Prozess
beendet werden, damit wieder Kapazität frei wird.

Grobe Speicherplanung: 1024 MiB minus 256 MiB für Betriebssystem, 128 MiB für
ttyd/weitere Dienste und 128 MiB Reserve ergeben 512 MiB für Spielprozesse.
Bei angenommenen 128 MiB RSS je Java-Prozess wären rechnerisch vier möglich;
für die erste Freigabe werden vorsichtig drei angesetzt. Diese Werte sind
Schätzungen und müssen auf der tatsächlichen Instanz gemessen werden.
Die Dienstdefinition setzt `-Xmx64m` für den Java-Heap und drei maximale
ttyd-Verbindungen. Native JVM-Anteile zählen zusätzlich zum Heap.
CPU, Burst-Credits und Verbindungsverwaltung können die effektive Kapazität
früher begrenzen als RAM.

### 17.2 Werkzeug und Durchführung

Als Werkzeug ist **Grafana k6 mit WebSocket-Unterstützung** vorgesehen.
Die offizielle Dokumentation beschreibt
[WebSocket-Tests](https://grafana.com/docs/k6/latest/using-k6/protocols/websockets/)
und [messbare Schwellwerte](https://grafana.com/docs/k6/latest/using-k6/thresholds/).
Für ttyd muss der Test dessen tatsächliches Verbindungs-/Nachrichtenprotokoll
und Origin-Verhalten unterstützen; ein einfacher HTTP-GET simuliert kein
spielendes Terminal. Vor Lastmessung wird eine einzelne Sitzung mit gültigen
Zügen, erwarteter Ausgabe und sauberem Verbindungsende verifiziert. Die volle
Browser-Bedienbarkeit bleibt zusätzlich WEB-01–03 vorbehalten.

1. In Staging die geplante Prod-Grösse, identische Laufzeit und Kandidaten-Artefakte installieren. Instanz, Konfiguration, Netzweg, freien RAM und CPU-Credits protokollieren. Keine parallele andere Abnahme und kein Lasttest auf Prod.
2. Last in Schritten von null auf ein, zwei und drei gleichzeitig aktive Spiele erhöhen, je eine Minute pro Stufe; dann drei Spiele zehn Minuten halten. Nach einem Spiel eine neue Sitzung starten. Pro Sitzung feste legale Züge bis zum Ergebnis verwenden; aktives Verhalten mit dokumentierten Eingabepausen simulieren.
3. Mindestens 100 Sitzungsstarts über Wiederholungen desselben Profils erfassen. Prompt-Latenzen und Erfolge zählen; parallel `MemAvailable`, Prozess-RSS/Anzahl, CPU, Credits, Dienstneustarts und Verbindungsfehler messen. Stufen-/Haltezeiten bei Wiederholungen beibehalten.
4. Für CAP-02 bei drei belegten Plätzen eine vierte Sitzung anfordern. Prüfen, ob ttyd sie abweist und die bisherigen Spiele weiterlaufen. Die sichtbare Fehlermeldung und das Verhalten sind im Browser zu bestätigen.
5. Bei OOM, Dienstneustart, weniger als 64 MiB verfügbarem RAM oder anhaltendem Fehleranteil über 5 % während 30 Sekunden sofort abbrechen. Schon ein unerwarteter Fehler bei maximal drei Spielen bedeutet «nicht bestanden», auch wenn die Schutz-Abbruchgrenze noch nicht erreicht ist.
6. Freigabe nur bei erfülltem Zeit-/Stabilitätsziel, mindestens 128 MiB verfügbarem RAM während der Haltephase und bestandener Kapazitätsabweisung. Nach Ende müssen Prozesse/Sitzungen wieder auf den Ausgangsstand zurückkehren. Rohdaten, Schwellwerte und PASS/FAIL mit Manifest und Konfiguration ablegen.

Falls kein JVM-Speicherbudget und keine Sitzungsgrenze umgesetzt sind, sind
Speichermangel, langsame Antworten, vom Betriebssystem beendete Prozesse und
abgebrochene Spiele mögliche Überlastfolgen. Das ist ein offenes Requirement,
keine bestehende Schutzfunktion. Eine kleinere Staging-Instanz erlaubt keine
verlässliche Hochrechnung auf Prod; Kapazität muss mit vergleichbarer Grösse
erneut geprüft werden. Für Wachstum wären zuerst Messungen, dann gezielte
Prozessbegrenzung, grössere Instanz oder mehrere Instanzen mit sauberer
Sitzungszuordnung zu beurteilen.

## 18. Umgebungsprüfungen und Abnahme auf Staging

`./gradlew environmentTest` erhält `TARGET_ENVIRONMENT`, `FRONTEND_URL`
und `CONSOLE_URL` aus dem gewählten Ziel. Der Task prüft Z16 und Z17 mit
begrenzten Wartezeiten. In Staging erscheinen ENV-03/04 als übersprungen.
Der Deployment-Workflow legt den Bericht nach dem Smoke-Test als Artefakt ab.

Für jede fachliche Staging-Abnahme WEB-01–03 und UAT-01–02 auswählen.
Diese Fälle belegen Spielende, Fehlerbehandlung, getrennte Sitzungen,
Regeln und Bedienbarkeit im echten Browser. Bei geändertem Laufzeitaufbau
zusätzlich OPS-02 prüfen. Die Suite ersetzt keine technischen Deploy-Gates.
Abnahmeentscheid und Fallnachweise nach dem in der
[Deployment-Anleitung](docs/deployment.md#abnahmeformat) beschriebenen Format
ablegen. Durchführung, Fehlerbefunde und Dauer bleiben bis zu einem realen
Staging-Lauf offen.

Öffentliche HTTP-Prüfungen sehen beispielsweise nicht, welches IAM-Profil
zugewiesen ist, ob getrennte States verwendet werden oder wie ein Restore
funktioniert. Diese Anforderungen sind anhand des OpenTofu-Plans, der
AWS-Konfiguration und eines protokollierten Wiederherstellungstests abzusichern.
