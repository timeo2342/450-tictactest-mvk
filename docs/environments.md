# Umgebungskonzept – TicTacTest

Version **1.0**, Stand **02.12.2026**, Verantwortung: **Timeo Lutz**.

Grundlage: Auftrag 324-1 «Umgebungen», ergänzt um die Abhängigkeiten aus den Web-Konsolen-Aufträgen und 324-2. Testziele, messbare Gates und Freigaben stehen im [Testkonzept](../TESTKONZEPT.md#11-tests-je-umgebung). Dieses Dokument beschreibt das Konzept; es bestätigt kein ausgeführtes Deployment.

## 1. Ausgangslage und Geltungsbereich

| Bestandteil | Nachweisbarer lokaler Stand | Geplante Erweiterung |
| --- | --- | --- |
| Entwicklung | Java 25, Gradle, Konsolenspiel, lokale Tests und DevContainer vorhanden | Browser-Konsole zusätzlich lokal betreiben |
| CI und Release | Workflows für Tests, Coverage, Mutationstests und versioniertes Release-JAR vorhanden | Frontend-Archiv, Komponentenmanifest und Deployment ergänzen |
| IaC | Grundgerüst für eine EC2-Instanz liegt separat als lokaler Entwurf vor | Grundlage fertigstellen, Web-Infrastruktur aufbauen, danach als Staging übernehmen |
| Browser und Cloud | Kein Browser-Frontend, ttyd-Dienst oder Cloud-Deployment im aktuellen Repository umgesetzt | Staging mit EC2, stabiler Adresse und S3-Frontend; getrennte Produktion |
| Promotion | Keine implementierten Staging-/Prod-Jobs oder Freigaben | Dieselben geprüften Release-Artefakte von Staging nach Prod übernehmen |

**Statusregel:** Die bestehende Konsolen-CI ist IST. Alle folgenden Cloud-Ressourcen, Betriebsregeln, Szenarien und zusätzlichen Tests sind SOLL, sofern sie nicht ausdrücklich als vorhanden bezeichnet sind. Die Beispieltags `v1.2.0` bis `v1.4.0` sind fiktiv. Es wurden dafür keine Releases erstellt.

## 2. Warum mehrere Umgebungen?

### 2.1 Was umfasst eine Umgebung bei uns?

Eine Umgebung besteht aus mehr als einer EC2-Instanz:

| Bestandteil | TicTacTest-Beispiel im Zielzustand |
| --- | --- |
| Infrastruktur | EC2, Security Group, Elastic IP, Frontend-Bucket, Instanzprofil, getrennt verwalteter State |
| Konfiguration | Konsolen-URL in `config.js`, Log-Level, erlaubte Origins, Sitzungsgrenze, Umgebungsname |
| Artefakte | Unverändertes Release-JAR und separat versioniertes Frontend-Archiv mit Prüfsummen |
| Daten | Laufende Spielzustände im Arbeitsspeicher, synthetische Prüfeingaben, Betriebslogs |
| Personen und Rechte | Entwickler, Tester, fachliche Freigabe und Betrieb mit unterschiedlichen Aufgaben |

### 2.2 Welche Probleme verhindert eine zweite Cloud-Umgebung?

Die drei wichtigsten Gründe sind: Änderungen unter realistischen AWS-Bedingungen prüfen, laufende Spiele vor Experimenten schützen und eine Version fachlich abnehmen, bevor sie allgemein genutzt wird. Beispielsweise würde eine falsche Konsolen-URL zunächst Staging betreffen. Ein neuer ttyd-Startparameter oder eine Java-Aktualisierung könnte dort geprüft werden, ohne produktive Sitzungen zu beenden. Das sind begründete Risiken, keine behaupteten bisherigen Produktionsvorfälle.

Die Trennung verhindert keine identischen Programmfehler, keine falsch gewählte Zielumgebung und keinen Ausfall des gemeinsamen Learner Labs. Gleicher AWS-Account, gemeinsame Region und ablaufende Lab-Zugangsdaten bleiben gemeinsame Risiken.

### 2.3 Warum reichen lokale Tests und CI nicht aus?

Sie prüfen Spiellogik und Konsolenein-/ausgabe. Sie prüfen heute weder echte AWS-Netzregeln noch S3-Konfiguration, Browser-WebSockets, das Instanzprofil oder den Dienststart unter Amazon Linux. Ein grüner Gradle-Lauf beweist deshalb noch nicht, dass die Browser-Anwendung erreichbar und bedienbar ist. Die CI ist eine kurzlebige Prüfumgebung und kein dauerhaftes Staging.

### 2.4 Warum nicht direkt in Prod testen?

Fehlerhafte Deployments, Neustarts und Lastversuche können laufende Spiele abbrechen. Ein bestandener Produktions-Smoke-Test ersetzt keine vorgängige Abnahme. In Prod sind deshalb nur kurze, kontrollierte Prüfungen vorgesehen; zerstörende Versuche und Lasttests gehören nach Staging.

### 2.5 Wer nutzt welche Umgebung und findet welche Fehler?

Entwickler finden lokal mit Unit-, Property- und Konsolentests Logikfehler. CI prüft jeden Kandidaten reproduzierbar. Tester und Betrieb prüfen in Staging Browser, AWS-Zugriff, Neustart und Versionswechsel. PO und Beta-Tester beurteilen dort die Verständlichkeit. Anwender nutzen Prod; Betrieb überwacht dort Erreichbarkeit und korrekte Version. Rollen sind im Lernprojekt teilweise dieselbe Person, eine unabhängige Abnahme muss deshalb ausdrücklich organisiert werden.

### 2.6 Welche zusätzliche Komplexität entsteht?

Zwei Cloud-Umgebungen verursachen doppelte Grundkosten, getrennte States und Konfigurationen, mehr Rechteverwaltung sowie Freigabe- und Rollback-Aufwand. Es kann zu Konfigurationsdrift kommen. Auch unterschiedliche aktive Versionen müssen nachvollziehbar bleiben. Für dieses kleine Spiel ist gerade die zweite dauerhaft laufende EC2-Instanz ein deutlicher Kostenfaktor; Staging darf ausserhalb geplanter Prüfungen gestoppt werden. Speicher und Elastic IP können dabei weiterhin Kosten verursachen.

### 2.7 Wann genügt eine Umgebung?

Für eine lokale Übung ohne externe Nutzer, Persistenz und Verfügbarkeitsanspruch genügt lokale Entwicklung mit CI. Sobald andere Personen eine stabile Browser-Version benötigen und gleichzeitig weiterentwickelt wird, lohnt sich die Trennung. Die Umgebungen sind kein Selbstzweck; gemeinsame Lab-Grenzen verhindern hier eine echte Hochverfügbarkeitslösung.

**Austausch:** Partnervergleich und Plenumsdiskussion sind noch nicht dokumentiert. Die drei Gründe und der Kosten-/Betriebsaufwand oben dienen als Diskussionsgrundlage.

## 3. Umgebungsmatrix

Dev mit Konsolenanwendung ist vorhanden; Browser-Dev sowie sämtliche Staging-/Prod-Angaben beschreiben den Zielzustand.

| Merkmal | Dev | Staging | Prod |
| --- | --- | --- | --- |
| Zweck | Schnell entwickeln und Fehler eingrenzen | Release technisch und fachlich abnehmen | Freigegebene Version stabil anbieten |
| Nutzer | Entwickler | Entwickler, Tester, PO, Beta-Tester, Betrieb | Anwender und Betrieb |
| Ort | Windows bzw. lokaler DevContainer | Eigene AWS-Ressourcen, `eu-central-1` | Getrennte AWS-Ressourcen, `eu-central-1` |
| Anwendung | Lokaler Build; Release-JAR für Browser-/Artefaktprüfung | Ausschliesslich ausgewählte Release-Artefakte | Genau in Staging freigegebene Artefakte |
| Auslöser | Entwickler startet lokal | Release-Veröffentlichung, alternativ expliziter manueller Wiederholungsauftrag | Bewusste Freigabe eines bestandenen Staging-Kandidaten |
| Laufzeit | Java 25; DevContainer Alpine/Temurin; Host kann abweichen | Amazon Linux 2023, Corretto 25, festgelegte ttyd-Version | Dieselbe freigegebene AMI-, Java- und ttyd-Version wie Staging |
| Infrastrukturgrösse | Rechnerabhängig | Zunächst eine `t3.micro`, 1 GiB RAM | Zunächst eine `t3.micro`, 1 GiB RAM; keine HA |
| Netzwerk | Lokale, getrennte Frontend-/Backend-Origins zur Prüfung | Eigene Elastic IP, Security Group, Bucket und URLs | Eigene Elastic IP, Security Group, Bucket und URLs |
| Debug/Fehler | Detaillierte Ausgabe erlaubt, keine Zugangsdaten loggen | Standard INFO; DEBUG nur zeitlich begrenzt für Fehlersuche | INFO/WARN/ERROR; verständliche Fehlermeldung statt interner Details |
| Daten | Beliebige Testspiele, jederzeit verwerfbar | Synthetische Spiele; keine echten Personendaten | Aktuell nur flüchtige Spiele; keine Rangliste oder Datenbank |
| Verlust/Backup | Laufende Spiele dürfen verloren gehen | Testspiele dürfen verloren gehen; Prüfprotokolle sichern | Neustart verliert Spiele; vorher ankündigen. Release-Artefakte, Konfiguration und State müssen wiederherstellbar sein |
| App-/Log-Zugriff | Entwickler lokal | App für benannte Tester; Logs nur berechtigte Projektpersonen | App öffentlich vorgesehen; Logs nur Betrieb |
| Administration | Lokaler Rechnerzugriff | SSH nur von festgelegter eigener `/32`-Adresse, sonst geschlossen | Geplanter Zugriff über SSM und LabInstanceProfile; kein öffentliches SSH. Verfügbarkeit im Lab zuerst nachweisen |
| Jederzeit zerstörbar? | Ja, lokale Daten beachten | Nach Sicherung der Prüfnachweise und ohne laufende Abnahme | Nur geplant und freigegeben; kein normales Deployment darf Ressourcen ersetzen |
| Erkennbarkeit | Lokale URL und DEV-Anzeige | STAGING-Banner, eigene URL, AWS-Tags und Zielbestätigung | PROD-Anzeige, eigene URL, AWS-Tags und ausdrückliche Freigabe |
| State und Isolation (eigene Zeile) | Kein Cloud-State nötig | Eigener Root und geschützter State | Anderer Root und geschützter State; kein Zugriff über Staging-State |
| Versionsnachweis (eigene Zeile) | Build-Commit bzw. ausgewählter Release | Komponentenmanifest und HTTP-Versionen | Protokoll des letzten erfolgreichen Deployments plus HTTP-Versionen |
| Kapazität (eigene Zeile) | Keine belastbare Cloud-Aussage | Drei parallele Spiele als zu prüfendes Ziel | Gleiche Grenze erst nach bestandener Prüfung; Überlastregel erforderlich |

Für die statische Frontend-Auslieferung ist S3 vorgesehen. HTTP reicht für den Unterrichtsprototyp nur nach bewusster Risikobewertung; für öffentlich genutzte Produktion ist HTTPS für **Frontend und Konsole** erforderlich. Ein HTTPS-Frontend darf keine unverschlüsselte Konsole einbetten. Diese Absicherung ist offen und ein Produktions-Freigabekriterium.

Eine spätere Rangliste würde eigene Daten je Umgebung, ein Backup-/Restore-Konzept und Datenschutzregeln erfordern. Sie ist heute weder vorhanden noch durch diese Matrix freigegeben.

## 4. Gleichheit, Unterschiede und Schutz vor Verwechslung

Staging und Prod sollen denselben Infrastrukturbaustein, dieselben Laufzeitversionen, denselben Startbefehl und denselben Netzwerkpfad verwenden. Mit gleicher Instanzgrösse kann Staging auch das Kapazitätsziel prüfen. Dev/CI müssen nicht dieselbe Infrastruktur haben; deshalb bleibt die Prüfung auf Amazon Linux notwendig.

Unterschiedlich sind Namen, URLs, Bucket, IP, State, Zugriffsrechte, Logzugang und Freigabe. Artefakte enthalten keine fest verdrahtete Umgebungsadresse. `config.js` wird aus den jeweiligen Infrastruktur-Outputs erzeugt und bei Frontend-Updates erhalten. Darin stehen nur öffentliche Einstellungen, niemals AWS-Zugangsdaten.

Vor Änderungen werden Umgebung, AWS-Account/Region, State und Ziel-URLs angezeigt und gegen die gewählte Umgebung geprüft. Ein Staging-Auftrag darf keine Prod-Variablen erhalten. Eindeutige Ressourcennamen und AWS-Tags ergänzen diesen Schutz; sie ersetzen keine Rechteprüfung. Gleiche Variablennamen in getrennten GitHub Environments vermeiden Sonderfälle. Diese Environments und Prüfungen sind noch einzurichten.

## 5. Artefakte und selektives Deployment

**Einmal bauen, mehrfach deployen:** CI erstellt beim Release das JAR und künftig das Frontend-Archiv. In Staging und Prod werden diese unverändert heruntergeladen, anhand ihrer SHA-256-Prüfsummen geprüft und installiert. Kein neuer Build bei Promotion oder Rollback. Anwendungsreleases führen kein `tofu apply` aus.

Ein geplantes Release-Manifest nennt Kandidaten-Tag, Quellcommit, Backend-Artefakt mit Quellrelease und Prüfsumme sowie Frontend-Artefakt mit Quellrelease und Prüfsumme. Unveränderte Komponenten dürfen auf ihr vorheriges Artefakt verweisen. Die angezeigten Komponenten-Versionen müssen daher zum Manifest passen, nicht pauschal beide zum jüngsten Kandidatentag. Konfiguration wird separat mit einer Prüfsumme erfasst.

**Vergleichsregel:** Jede Umgebung führt ihren eigenen letzten erfolgreich installierten Komponentenstand. Der Kandidat wird mit diesem Stand verglichen, nicht bloss mit dem vorher veröffentlichten Tag oder dem letzten Commit. Backend, Frontend sowie gemeinsame Laufzeit-/Build-/Deployment-Dateien werden getrennt bewertet. Gemeinsame Änderungen erzwingen die betroffenen Prüfungen; eine reine Dokumentationsänderung benötigt keinen Dienstneustart.

Beim ersten Deployment oder nach einem Neuaufbau werden beide Komponenten installiert. Danach werden nur abweichende Komponenten übertragen. Nicht mehr enthaltene Frontend-Dateien werden entfernt, die Infrastruktur-Konfiguration bleibt erhalten. Bei einem Backend-Wechsel wird der Dienst kontrolliert neu gestartet; laufende Spiele können verloren gehen.

Der erfolgreiche Zielstand wird erst nach passenden HTTP-Versionen und bestandenem Smoke-Test gespeichert. Ein Teilfehler wird als fehlgeschlagener Versuch mit beobachtetem Komponentenstand protokolliert; er darf nicht als neuer erfolgreicher Ausgangspunkt gelten. Vor einem weiteren Versuch muss der Ist-Zustand geprüft und entweder der vollständige Kandidat hergestellt oder der vorherige freigegebene Zustand zurückgespielt werden. Ein unklarer Mischstand blockiert die Promotion.

## 6. Promotion und Auslöser

```mermaid
flowchart LR
  D[Dev / Feature-Branch] -->|G1: PR und CI| M[main]
  M -->|G2: expliziter Release-Tag| R[Unveränderliche Release-Artefakte]
  R -->|G3: Release-Deployment| S[Staging]
  S -->|G4: technische und fachliche Freigabe| P[Prod: dieselben Artefakte]
```

Die Kriterien und Zuständigkeiten für **G1–G4** sind verbindlich im [Testkonzept, Abschnitt 13](../TESTKONZEPT.md#13-quality-gates) beschrieben. Ein normaler Push auf `main` darf kein Cloud-Deployment auslösen. Die vorhandene GitHub-Pages-Veröffentlichung ist lediglich die Coverage-Zeitreihe, kein Anwendungsdeployment.

Ein Release erhält eine nachvollziehbare Kennzeichnung: bereit für Staging, in Prüfung, abgelehnt oder für Prod freigegeben. Eine Freigabe gilt nur für das bezeichnete Komponentenmanifest und die geprüfte Zielkonfiguration. Neue Version oder relevante Konfigurationsänderung verlangt erneute Prüfung. Die geplante automatische Release-Auslieferung nach Staging darf eine Prod-Freigabe nicht vorwegnehmen.

## 7. Versionsszenarien

Die Tabellen zeigen bewusst gleichzeitig unterschiedliche Stände. `main` ist ein Quellstand und keine laufende Umgebung. Alle Beispiele sind Planung.

### A. Normale Promotion

| Schritt | main / Dev | Staging | Prod |
| --- | --- | --- | --- |
| Ausgangspunkt | Arbeit für 1.3.0 | 1.2.0 | 1.2.0 |
| G1/G2 bestanden | Commit für Tag `v1.3.0` | 1.2.0 | 1.2.0 |
| Release installiert | Eventuell schon nächste Entwicklung | Kandidat 1.3.0, Prüfung läuft | 1.2.0 |
| G3/G4 bestanden | Unabhängig davon | Freigegebenes Manifest 1.3.0 | Dasselbe Manifest 1.3.0 |

Ein Entwickler erstellt nach bestandenen PR-Gates bewusst den Release-Tag. Der Release-Workflow baut die Artefakte. Staging prüft diese unter AWS-Bedingungen, PO/Reviewer geben sie frei und Betrieb übernimmt dieselben Dateien nach Prod. Der HTTP-Versionscheck bestätigt die tatsächlich laufenden Komponenten.

### B. Abgelehntes Zwischenrelease

| Schritt | main / Dev | Staging | Prod |
| --- | --- | --- | --- |
| Ausgangspunkt | 1.2.0 | BE 1.2.0 / FE 1.2.0 | BE 1.2.0 / FE 1.2.0 |
| 1.3.0 ändert Backend | Stand 1.3.0 | BE 1.3.0 / FE 1.2.0, abgelehnt | Weiterhin BE 1.2.0 / FE 1.2.0 |
| 1.4.0 ändert danach nur Frontend | Stand 1.4.0 enthält auch Backend-Änderung aus 1.3.0 | BE aus 1.3.0 / FE aus 1.4.0; neue vollständige Prüfung | Weiterhin 1.2.0 |
| 1.4.0 besteht neue Abnahme | Stand 1.4.0 | Freigegebenes Gesamtmanifest | **Backend und Frontend** gegenüber Prod 1.2.0 aktualisieren |

Ein Vergleich nur `v1.3.0..v1.4.0` würde das Backend für Prod fälschlich überspringen. Die frühere Ablehnung bleibt dokumentiert. Ist der Ablehnungsgrund ein unveränderter Backend-Fehler, muss auch 1.4.0 abgelehnt werden. Nur wenn der Grund behoben bzw. die frühere Bewertung nachvollziehbar geklärt und der neue Gesamtstand erneut freigegeben wurde, ist die letzte Zeile zulässig. Ein neuer Tag allein hebt keine Sperre auf.

### C. Hotfix bei belegtem Staging und weiterentwickeltem main

| Schritt | main / Dev | Staging | Prod |
| --- | --- | --- | --- |
| Fehler entdeckt | Unfertige Arbeit für 1.4.0 | Kandidat 1.3.0 | Freigegebenes 1.2.0 mit kritischem Fehler |
| Hotfix-Zweig | Weiterhin künftige Entwicklung; separater Zweig ab `v1.2.0` | 1.3.0-Prüfung pausieren und Zustand sichern | Noch 1.2.0 |
| Hotfix prüfen | Nur Korrektur und passender Changelog-Eintrag im Hotfix-Commit | Vorübergehend 1.2.1 mit Regressionstests | Noch 1.2.0 |
| Hotfix freigeben | Korrektur auch nach main übernehmen | Freigegebenes 1.2.1 | 1.2.1 |
| Nächsten Kandidaten prüfen | Fix in nächster Version enthalten | Neuer Kandidat mit Fix, etwa 1.3.1 oder 1.4.0 | 1.2.1 |

**Gewähltes Vorgehen:** Einen kurzlebigen Hotfix-Zweig direkt vom produktiven Tag erstellen, die Korrektur dort isolieren und prüfen. Den Hotfix-Commit **H** mit einem normalen Merge nach `main` übernehmen, bevor dessen Tag veröffentlicht wird. Dann `v1.2.1` auf **H** setzen, nicht auf den Merge-Commit mit unfertigen Funktionen. Damit erfüllt H die bestehende Release-Prüfung `git merge-base --is-ancestor HEAD origin/main`. Ein Squash-/Rebase-Merge allein erhält H nicht als Vorfahren und passt nicht zu diesem Ablauf; das Merge-Verfahren muss vorher feststehen. Die PR-Gates bleiben verpflichtend, auch wenn zusätzliche Tests wegen des Coverage-Vergleichs notwendig sind.

```mermaid
gitGraph
  commit id: "Produktionsstand" tag: "v1.2.0"
  branch hotfix
  checkout main
  commit id: "Kandidat" tag: "v1.3.0"
  commit id: "unfertig fuer 1.4.0"
  checkout hotfix
  commit id: "H: nur Fehlerkorrektur" tag: "v1.2.1"
  checkout main
  merge hotfix id: "H unveraendert uebernehmen"
```

Das Diagramm zeigt die Tag-Zuordnung, nicht den Zeitpunkt des Pushs: Der Release-Tag wird erst veröffentlicht, wenn H auf dem entfernten `main` erreichbar ist. Bei Merge-Konflikten muss die Korrektur im zukünftigen Code zusätzlich geprüft werden. `latest` ist kein zulässiges Deployment-Ziel, da Versionsnummer, Veröffentlichungszeit und laufender Stand auseinanderliegen können.

Alternativen: Ein Fix direkt auf `main` wäre einfacher, würde hier aber unfertige 1.4.0-Funktionen in den Hotfix nehmen. Dauerhafte Release-Branches erleichtern parallele Wartung, verursachen für dieses kleine Projekt aber zusätzliche Merge- und Gate-Regeln. Sollte die Branch-Regel keinen normalen Merge erlauben, ist der gewählte Ablauf zunächst blockiert; die Release-Prüfung darf nicht stillschweigend entfernt werden.

Staging wird für den dringenden Hotfix vorübergehend umgestellt; eine zusätzliche temporäre Umgebung würde parallele Abnahme erlauben, kostet aber Ressourcen und Pflege. Nach dem Hotfix darf der alte 1.3.0-Kandidat ohne Korrektur nicht nach Prod. Der nächste Kandidat erhält eine neue unveränderliche Version und eine neue Abnahme. Alte Nachweise verlieren bei der Unterbrechung ihre Freigabewirkung.

### D. Rollback nach einer fehlerhaften Promotion

| Schritt | main / Dev | Staging | Prod |
| --- | --- | --- | --- |
| Vor dem Vorfall | Weitere Entwicklung | 1.4.0 | 1.4.0 verursacht Problem |
| Rückkehr | Quellstand bleibt erhalten | Fehler reproduzieren | Letztes **freigegebenes**, kompatibles Manifest, z. B. 1.3.1 |
| Danach | Neue Korrekturversion | Korrektur neu prüfen | 1.3.1 bis zur erneuten Promotion |

Ist 1.3.0 wie in B abgelehnt, ist es kein Rollback-Ziel. Ein Rollback wählt ausdrücklich das gespeicherte Manifest mit beiden Komponenten und Konfiguration; er setzt weder Git-Historie noch Tags zurück und baut nichts neu. Versions- und Smoke-Prüfung müssen danach erneut bestehen. Der installierte Ausgangsstand wird entsprechend aktualisiert, damit das nächste selektive Deployment korrekt vergleicht.

Rollback ist schneller, wenn eine bekannte, kompatible Version verfügbar ist. Ein Hotfix ist nötig, wenn die frühere Version denselben Fehler hat oder Daten-/Schnittstellenänderungen eine Rückkehr verhindern. Heute existiert keine persistente Datenbank; bei einer späteren Datenbank wären Migration, Backup und Restore vorab zu klären. Zuständigkeit und Freigabe für den Rückfall regelt das [Testkonzept](../TESTKONZEPT.md#16-rollback-und-wiederaufnahme).

## 8. Geplante Infrastrukturtrennung

| Ansatz | Vorteil | Nachteil / Entscheidung |
| --- | --- | --- |
| Ein Root, je Umgebung Variablendatei und State | Wenig Dateien | Zielwahl über Parameter leichter verwechselbar; State-Auswahl muss strikt abgesichert sein |
| Ein Root mit Workspaces | Gleicher Code und separate States möglich | Aktiver Workspace ist leicht zu übersehen; allein keine Zugriffs- oder Ressourcenisolation |
| Gemeinsames Modul, getrennte Roots `infra/envs/staging` und `infra/envs/prod` | Gemeinsamer Ressourcencode, ausdrückliche Zielverzeichnisse und eigene States | Etwas mehr Struktur; für dieses Projekt gewählt |

Diese Struktur ist noch nicht implementiert. Jede Umgebung soll eigene Namen, Bucket, IP, Security Group und State besitzen; dieselbe modulare Definition verhindert kopierten Ressourcencode. States und Sicherungen gehören in einen privaten, geschützten Speicher mit Verschlüsselung und gegenläufig abgesicherten Schreibzugriffen. Vor einem Remote-Backend sind dessen im Lab verfügbare Sperr- und Berechtigungsmöglichkeiten zu prüfen. Keine State-Datei, private Schlüssel oder Zugangsdaten in Git bzw. im öffentlichen Frontend-Bucket.

Falls schon bestehende Ressourcen später in den Staging-Root übernommen werden: zuerst Identitäten/Outputs und State sichern, dann Backend und Adressen kontrolliert migrieren (`moved` oder gezieltes `state mv`, passend zur tatsächlich eingesetzten OpenTofu-Version), abschliessend Plan prüfen. Kein `apply`, solange ein unbeabsichtigtes Löschen/Ersetzen von EC2, IP oder Bucket angezeigt wird. Eine Umbenennung der Codeadresse darf nicht versehentlich neue Cloud-Ressourcen erzeugen.

Infrastruktur wird weiterhin bewusst mit Plan/Apply geändert, unabhängig vom Anwendungsrelease. Ein Test muss später nachweisen, dass Staging aktualisiert oder zerstört werden kann, ohne Prod zu verändern. Separate States verhindern keine absichtlich oder versehentlich gegen den Prod-Root gestartete Aktion; Zielprüfung, Rechte und Review bleiben notwendig.

Lab-Zugangsdaten laufen ab und werden nur als geschützte Zugangsdaten hinterlegt. GitHub-Variablen enthalten öffentliche Outputs wie URLs oder Bucket-Namen, Secrets enthalten die temporären AWS-Zugangsdaten. Deployment-Jobs müssen das gewählte GitHub Environment ausdrücklich angeben. Im Learner Lab werden bestehende Rollen/Instanzprofile genutzt, keine neuen IAM-Rollen vorausgesetzt. Abgelaufene Zugangsdaten führen zum Abbruch; nach Aktualisierung wird derselbe Release erneut verwendet.

## 9. Noch zu erledigen und Nachweise

- IaC-Grundlagenauftrag mit erfolgreichem Plan/Apply/Destroy und dokumentierten Kosten abschliessen.
- Unverändertes Release-JAR lokal über ttyd spielen: eigener Java-Prozess je Sitzung, ausschliesslich Spielstart, keine Shell; separates statisches Frontend mit Runtime-Konfiguration und Komponenten-Versionen.
- Zunächst eine funktionierende Cloud-Umgebung von Hand aufbauen; zwei Artefaktversionen ohne Infrastruktur-Neuaufbau wechseln und Neustart prüfen.
- Diese Umgebung kontrolliert als Staging übernehmen, Prod getrennt aufbauen und Ressourcen-/State-Isolation nachweisen.
- Release-Assets und Komponentenmanifest ergänzen; gezielte Deployments, HTTP-Prüfungen, Fehlerbehandlung und umgebungsspezifischen letzten Erfolgsstand implementieren.
- GitHub Environments, notwendige Berechtigungen, HTTPS, Protokollablage und G3/G4 einrichten. Vier Änderungsfälle nachweisen: nur Backend, nur Frontend, beides, `main` ohne Release.
- Testplan ausführen, Ergebnisse je Version ablegen; Partnervergleich, Review und fachliche Freigabe dokumentieren. Die vorliegende Konzeptfassung allein ersetzt diese Nachweise nicht.

### Grundlagen

- `2026_11_25.zip`: Auftrag 324-1 Umgebungskonzept, 324-2 Infrastrukturtrennung und 450-1 Testkonzept/Promotion.
- `2026_11_04.zip`: Aufträge lokale Web-Konsole, manuelles Cloud-Deployment und Release-basiertes Deployment.
- `2026_10_28.zip`: Grundlagenauftrag OpenTofu / erste Cloud-Infrastruktur.
- Repository: [Workflows](../.github/workflows/), [Release-Prozess](../RELEASE.md), [Testkonzept](../TESTKONZEPT.md).
