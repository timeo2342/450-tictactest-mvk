# Deployment von TicTacTest

Stand: lokale Umsetzung von 324-2 und 324-3. Die vorhandene Infrastruktur unter `infra/` bleibt als Ausgangspunkt erhalten. Die zwei neuen OpenTofu-Roots, das Frontend und das Release-Deployment sind vorbereitet. Die Nachweise am Ende entstehen erst nach einem Lauf im Learner Lab und auf GitHub.

## 1. Infrastruktur und Ziele

| Ziel | OpenTofu-Root | Zugriff | Daten |
| --- | --- | --- | --- |
| staging | `infra/envs/staging` | Optional SSH aus genau einer IPv4 `/32`, ansonsten SSM; HTTP als Lab-Prototyp oder HTTPS über einen DNS-Namen | Eigene EC2, Elastic IP, Website-Bucket, privater Delivery-Bucket und eigener State |
| prod | `infra/envs/prod` | SSM, keine eingehende SSH-Regel, HTTPS über DNS oder Elastic IP | Getrennte Ressourcen, eigener State, S3-Versionierung und EC2-Löschschutz |

Beide Roots verwenden dasselbe Modul mit Amazon Linux 2023 x86_64, Corretto 25, ttyd und Caddy. ttyd bindet nur lokal, startet pro Verbindung das unveränderte JAR und läuft ohne Root-Rechte. Caddy stellt den Browserzugang und den Versionsendpunkt bereit. Für HTTPS nutzt das Frontend die regionale S3-Objektadresse mit `/index.html`. Die Konsole verwendet einen eigenen DNS-Namen oder direkt die Elastic IP. Im IP-Modus nutzt Caddy das [Let's-Encrypt-Profil für kurzlebige IP-Zertifikate](https://letsencrypt.org/2026/01/15/6day-and-ip-general-availability). Für die Erneuerung muss die Instanz rechtzeitig erreichbar sein.

Bei direkten IP-Aufrufen können Clients den TLS-Servernamen weglassen. Caddy verwendet im IP-Modus die Elastic IP als Standard-SNI, damit es das passende öffentliche Zertifikat auswählt.

Der Delivery-Bucket bleibt privat. Das Instanzprofil `LabInstanceProfile` muss den SSM-Agenten registrieren und das gezielte Lesen der bereitgestellten JAR-Datei erlauben. Der Deployment-Zugang braucht STS, EC2-/S3-Tag-Lesezugriff, das Schreiben der benötigten S3-Objekte sowie SSM Run Command für die passenden Instanzen. Prüfe diese Rechte im Lab und ändere bei fehlenden Berechtigungen das Zielkonzept mit dem Projektverantwortlichen. Gemeinsame Lab-Zugangsdaten sind eine Grenze der Rechteisolierung. Die Roots, Zielprüfung und Tags trennen Deployments; sie ersetzen getrennte produktive IAM-Zugänge nicht.

### Frische Umgebung aufbauen

1. Lab starten, eine erlaubte Region prüfen, AWS CLI und OpenTofu bereitstellen und `aws sts get-caller-identity` ausführen. Die Beispiele verwenden N. Virginia (`us-east-1`). Keine Zugangsdaten in die OpenTofu-Variablen schreiben.
2. Je Root `terraform.tfvars.example` als `terraform.tfvars` kopieren. Die Beispiele enthalten die offiziellen Prüfsummen für ttyd und Caddy. Prod verwendet standardmässig `public_ip_tls = true` und benötigt damit keine eigene Domain. Alternativ `console_hostname` setzen. Für Produktionsnähe dieselbe explizite `ami_id` und auch für Staging HTTPS verwenden.
3. Pro Ziel die beiden S3-Buckets mit `Initialize-DeploymentBuckets.ps1` vorbereiten, danach `init`, `validate` und `plan` ausführen. Ziel, Region, AWS-Account und geplante Änderungen prüfen. State-Backups ausserhalb von Git sichern.
4. Den geprüften Plan anwenden. Mit eigenem DNS-Namen dessen A-Record auf `public_ip` setzen. HTTPS benötigt ein öffentlich gültiges Zertifikat. Per `aws ssm describe-instance-information` und Cloud-Init-Log prüfen, ob die Instanz bereit ist.
5. Die Outputs je Ziel nach GitHub übernehmen. Der Browser meldet bis zum ersten Release, dass TicTacTest noch nicht verfügbar ist.

```powershell
.\scripts\Initialize-DeploymentBuckets.ps1 -Target staging -Region us-east-1
tofu -chdir=infra/envs/staging init
tofu -chdir=infra/envs/staging validate
tofu -chdir=infra/envs/staging plan -out=staging.tfplan
tofu -chdir=infra/envs/staging apply staging.tfplan
tofu -chdir=infra/envs/staging output -json deployment_variables
```

Für Prod dieselben Schritte mit `-Target prod`, Root `infra/envs/prod` und einem eigenen Plan wiederholen. Der AWS-Provider liest bei `aws_s3_bucket` auch die Object-Lock-Konfiguration. Das Learner Lab sperrt diese Abfrage. Das Startskript erstellt deshalb nur die Bucket-Hüllen und prüft bei vorhandenen Buckets Eigentümer, Region und Tags. OpenTofu verwaltet weiter Website-Konfiguration, Versionierung, Zugriffsschutz und Startdateien. Vorhandene Buckets werden mit `removed` und `destroy = false` aus der alten Ressourcenverwaltung übernommen und bleiben beim Abbau der EC2-Umgebung bestehen. Ein späteres Löschvorhaben für einen Bucket muss separat geprüft werden.

Der Website-Bucket erlaubt öffentlich das Lesen der vorgesehenen Website-Dateien. Der Delivery-Bucket bleibt privat. Wenn das Lab die öffentliche Auslieferung auf Kontoebene verhindert, braucht das Frontend einen anderen erlaubten Auslieferungsweg.

Falls ein früherer Apply die Buckets angelegt hat und der Refresh der alten Ressourcen am Object-Lock-Fehler scheitert, zuerst den State sichern und die Bucket-Namen mit dem Startskript prüfen. Danach nur die alten Adressen `module.tictactest.aws_s3_bucket.frontend` und `module.tictactest.aws_s3_bucket.deployment` mit `tofu state rm` aus dem betroffenen Root entfernen. Die Buckets bleiben bestehen. Vor dem nächsten Apply einen neuen Plan ohne Löschvorgänge prüfen.

### Bestehende Instanz als Staging übernehmen

Im Arbeitsverzeichnis liegt nur ein Entwurf der alten Einzel-EC2-Konfiguration. Bei fehlendem alten State ist ein frischer Staging-Aufbau der passende Weg. Falls die ursprüngliche Instanz tatsächlich existiert, Operationen pausieren, den State sichern und die alten Werte für Projektpräfix, AMI, Subnetz, SSH-Schlüssel und CIDR übernehmen. In Staging `legacy_prefix` auf das alte `project_name` und `bootstrap_on_launch = false` setzen. Die neue Konfiguration darf die laufende EC2 nicht ersetzen.

Für einen lokalen State sind die folgenden Adressen aus dem Grundlagenauftrag zu übernehmen. Bei Remote-State stattdessen das passende Verfahren des Backends verwenden. Keine zwei States dieselbe Ressource verwalten lassen. Aus dem Repo-Root mit OpenTofu und einem geprüften Backup ausführen:

```bash
tofu -chdir=infra/envs/staging init
tofu -chdir=infra state mv -state=terraform.tfstate -state-out=envs/staging/terraform.tfstate 'aws_key_pair.ssh' 'module.tictactest.aws_key_pair.ssh[0]'
tofu -chdir=infra state mv -state=terraform.tfstate -state-out=envs/staging/terraform.tfstate 'aws_security_group.server' 'module.tictactest.aws_security_group.server'
tofu -chdir=infra state mv -state=terraform.tfstate -state-out=envs/staging/terraform.tfstate 'aws_vpc_security_group_ingress_rule.ssh' 'module.tictactest.aws_vpc_security_group_ingress_rule.ssh[0]'
tofu -chdir=infra state mv -state=terraform.tfstate -state-out=envs/staging/terraform.tfstate 'aws_vpc_security_group_egress_rule.outbound' 'module.tictactest.aws_vpc_security_group_egress_rule.outbound'
tofu -chdir=infra state mv -state=terraform.tfstate -state-out=envs/staging/terraform.tfstate 'aws_instance.server' 'module.tictactest.aws_instance.server'
tofu -chdir=infra/envs/staging plan
```

Falls die bestehende Web-Umgebung bereits eine Elastic IP und einen Website-Bucket hat, ihre tatsächlichen Namen und State-Adressen zuerst ermitteln. Die Adressen ins Modul übernehmen und den Bucket-Namen in Modul und Plan so abstimmen, dass er unverändert bleibt. Eine neu zugeordnete Elastic IP ändert die IP einer ursprünglichen EC2 ohne feste Adresse. Für bestehende DNS-/Frontend-URLs sind vor der Migration alte und geplante Outputs abzugleichen. Erst nach einem Plan ohne unbeabsichtigte Ersetzung anwenden. Nach Zuordnung des Instanzprofils das Bootstrap-Skript aus `output -raw bootstrap_script` einmal auf der bereits laufenden Instanz per SSM oder Staging-SSH als Administrator ausführen. Es lädt Laufzeitkomponenten, kein Anwendungsrelease. Neue Starts der EC2 behalten die auf Disk installierte Release-Datei bei.

Für den Isolationsnachweis bei verfügbaren Labs zuerst beide Ziel-URLs prüfen und ihre Version notieren. Einen Prüfplan für den Abbau ausschliesslich im Staging-Root prüfen. Nach dem Staging-Neuaufbau dessen neue Outputs in GitHub übernehmen, dasselbe Release erneut ausrollen und Prod-Version und Erreichbarkeit vor, während und nach der Staging-Änderung belegen. Die Beispiele in `environments.md` ersetzen diesen Nachweis nicht.

## 2. GitHub Environments und Zugangsdaten

Unter Repository Settings → Environments `staging` und `prod` anlegen. Die Namen der Variablen sind in beiden Zielen gleich. Die Werte kommen aus `tofu output -json deployment_variables`. Prod benötigt zusätzlich `STAGING_DELIVERY_BUCKET` mit dem privaten Staging-Delivery-Bucket, damit der Prod-Job den zuletzt geprüften Zielstand lesen kann. Der manuell auslösbare Workflow **Show deployment configuration** zeigt ausgewählte Zielwerte und den Konfigurationshash. Es werden keine Secrets ausgegeben.

- `staging`: Deployment-Branch `main` für manuelle Wiederholung und Deployment-Tags `v*` für automatische Releases zulassen.
- `prod`: Nur Branch `main` als Ausführungsref zulassen. Die Eingabe ist ein streng geprüftes Release-Tag `vMAJOR.MINOR.PATCH`, auch beim Hotfix. Ein Tag-Workflow kann Prod damit nicht direkt auslösen.
- `prod`: Required Reviewer gemäss Testkonzept setzen, Selbstfreigabe verhindern und Administrator-Bypass deaktivieren. Eine unabhängige Person muss den Lauf freigeben. Den bereits existierenden Schutz für `main` auch für Abnahme- und Workflow-Dateien anwenden.
- `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` und `AWS_SESSION_TOKEN` sind die temporären Lab-Secrets. Gleiches AWS-Konto und gleiche temporäre Sitzung können Repository-Secrets verwenden. Falls getrennte Rollen verfügbar sind, Secrets im jeweiligen Environment setzen. Region, S3-Namen und URLs sind Variablen.
- Private SSH-Schlüssel, State und AWS-Zugangsdaten niemals im Git-Repository oder Website-Bucket ablegen. SSM vermeidet einen SSH-Key in der Deployment-Pipeline.

Nach einem Neuaufbau alle Outputs mit dem gewählten Environment abgleichen. Mindestens Instanz-ID, IP/DNS, Frontend- und Konsolen-URL, Bucket-Namen und der Konfigurationshash können sich ändern. Erst den Konfigurationsworkflow prüfen, dann das gewünschte Release explizit einspielen. Abgelaufene Lab-Credentials schlagen bei STS vor dem Deployment fehl. Lab neu starten und alle drei Secrets aktualisieren. Danach das **gleiche Tag** über den manuellen Workflow erneut verwenden. Ist die 24-Stunden-Frist verstrichen oder hat sich die Zielkonfiguration geändert, betroffene Prüfungen und Abnahme für dieses Tag aktualisieren.

## 3. Release, Promotion und Rollback

1. Ein Tag `vMAJOR.MINOR.PATCH` auf einem Commit aus der Historie von `main` löst **Application Release** aus. CI erstellt das JAR, das Frontend-ZIP und `release-manifest.json` und verifiziert die veröffentlichten Anhänge. Build und Release-Gates bleiben erhalten.
2. Der erfolgreiche Release-Job startet Staging. Der Deployment-Job prüft AWS-Account und Ressourcentags. Er vergleicht beide Komponenten gegen den zuletzt tatsächlich verifizierten Stand der Zielumgebung. Bei unveränderten Eingaben kann Staging frühere Release-Dateien im selben Kandidaten weiterverwenden. Der vollständige Staging-Stand mit den exakten Quellen und SHA-256-Werten wird festgehalten.
3. Erst nach HTTP-/Versionschecks, vollständigem Konsolenspiel über WebSocket und `environmentTest` wird der Zielstand im privaten Bucket bestätigt. Die Reports und `receipt.json` sind im Workflow-Lauf abrufbar. Ein Fehlschlag hinterlässt eine offene Deployment-Markierung. Eine Wiederholung prüft und repariert den vollständigen Zielzustand. Staging und Prod haben getrennte Concurrency-Gruppen.
4. Die Abnahme für Staging ausführen und die geprüfte Version protokollieren. `docs/abnahme/<tag>.md` und `docs/abnahme/<tag>.json` per Review in `main` aufnehmen. Ein abgelehnter Release wird dauerhaft durch `decision: rejected` für dieses Tag dokumentiert. Keine bestehende Ablehnung als Freigabe umschreiben. Korrekturen brauchen ein neues Tag.
5. **Application Deployment** auf `main` mit dem gewählten Tag, `target=prod`, `mode=promote` auslösen. Vor dem Review prüft der Preflight den Release, den Abnahmeentscheid und das GitHub-Artefakt des erfolgreichen Staging-Laufs. Im Workflow-Protokoll sind Abnahme und Lauf verlinkt. Nach dem unabhängigen GitHub-Review prüft der Prod-Job Werte, Freigabefrist und tatsächlichen Staging-Stand erneut. Er übernimmt die Staging-Artefakte unverändert und vergleicht sie mit dem letzten Prod-Stand. Pro Komponente kann ein anderes Quelltag angezeigt werden.
6. Der manuelle Modus `staging/redeploy` spielt ein bestehendes Tag neu ein. `prod/rollback` nutzt ausschliesslich bereits erfolgreich in Prod geprüfte und freigegebene Artefakte mit kompatibler Zielkonfiguration. Auch hier läuft der GitHub-Review. Ist der erste Prod-Aufbau fehlgeschlagen, bleibt die Wartung/Abschaltung der Rückfallweg, bis ein gültiger Prod-Stand vorhanden ist.

Das Frontend wird vollständig in einen nach Prüfsumme benannten Präfix geschrieben. Erst dann schaltet `version.json` die aktive Seite um. Alte Dateien sind darin nicht enthalten; alte S3-Präfixe bleiben für die Wiederherstellung erhalten. `config.js` und die Startseite werden von OpenTofu verwaltet. Das Backend wechselt das JAR über einen lokalen Versionslink und startet den Dienst neu. Laufende Partien können dabei abbrechen; den Wechsel ankündigen. Eine fehlgeschlagene Prüfung setzt Prod nicht stillschweigend auf irgendeine Version zurück. Der protokollierte alte, freigegebene Stand ist über den Rollback-Modus verfügbar.

### Abnahmeformat

Das lesbare Markdown-Protokoll führt Tag, Umgebung, Datum, prüfende Person, relevante Test- und Workflow-Links, Fälle mit Soll/Ist/Ergebnis, Fehlerklasse und Entscheid auf. Die JSON-Datei ist die maschinenlesbare Entscheidung. Das Beispiel unter `docs/abnahme/decision.example.json` enthält Platzhalter. Für Ablehnung reichen `tag` und `decision: rejected` in JSON sowie das begründete Markdown-Protokoll. Der Staging-Lauf druckt den Hash der kanonischen Receipt und `receipt.json` enthält den Hash des Release-Manifests. Für Prod zeigt **Show deployment configuration** `prod_config_sha256`. Als `rollback_target` das freigegebene kompatible Tag angeben. Ist beim Erstdeployment oder nach einem Konfigurationswechsel kein kompatibles Ziel vorhanden, setzt `maintenance` einen im Abnahmeprotokoll bestätigten Abschalt- oder Wartungsplan voraus.

### Hotfix-Anleitung

1. Den tatsächlich produktiven Kandidaten und seine Komponenten aus `state/accepted.json` in Prod ermitteln. Den vorherigen Staging-Kandidaten notieren. Ein neues Hotfix-Branch `hotfix/<version>` vom produktiven Tag erstellen.
2. Einen Regressionstest für den Vorfall hinzufügen und das erwartete Fehlschlagen vor der Korrektur festhalten. Nur den Fix, den Test und den datierten Changelog-Eintrag mitbringen. Keine unfertige Funktion übernehmen.
3. Den Hotfix-Commit per **Merge-Commit** in `main` übernehmen. Der Tag gehört auf den originalen Fix-Commit, der nun Vorfahr von `main` ist. Squash oder Rebase ändern diese Commit-ID und erfüllen die Abstammungsprüfung für den ursprünglichen Commit nicht. Erst nach grüner PR-CI und bestätigter Abstammung das neue Patch-Tag veröffentlichen.
4. Der Release deployt temporär nach Staging. Regression und Abnahme protokollieren. Nach Promo gemäss regulärem Ablauf nur dieses Tag nach Prod bringen. Bei Bedarf Staging danach per `staging/redeploy` auf seinen notierten Stand oder auf einen neueren Kandidaten bringen. Eine vorherige Abnahme verliert beim erneuten Deployment ihre Gültigkeit. Der nächste Kandidat für Prod muss den Hotfix enthalten.
5. Verifizieren, dass die neue Prod-Receipt nur den erwarteten Komponentenwechsel ausweist, `main` den Fix enthält und die Korrektur im nächsten Release erhalten bleibt. GitHubs Anzeige **Latest** hat keine Auswirkung auf Auslieferung und Neustart; beide verwenden explizite Versionsinformationen.

## 4. Nachweise für die praktische Abgabe

Diese Tabelle ist ein Prüfplan. Trage nach der tatsächlichen Durchführung die Links zu den Workflow-Läufen, die Vorher-/Nachher-Versionen aus den Staging- und Prod-Receipts und das Ergebnis ein.

| Nachweis | Erwartetes Ergebnis | Lauf / Versionen / Ergebnis |
| --- | --- | --- |
| Normale Promotion | Identische SHA-256-Werte für JAR und Frontend in beiden bestätigten Receipts | Offen |
| Ablehnung und Folgerelease | Abgelehntes Tag blockiert Prod. Der spätere Kandidat aktualisiert jede von Prod aus fehlende Komponente | Offen |
| Fehlgeschlagenes Gate | Falsche Konsole oder Versionsprüfung in Staging lässt den Job fehlschlagen. Preflight lässt keine Prod-Freigabe für diesen Lauf zu | Offen |
| Hotfix | Nur der Fix wird produktiv, danach enthält `main` die Korrektur. Staging ist wiederhergestellt oder hat einen neueren Kandidaten | Offen |
| Rollback | Unterbrechung dokumentiert und frühere, kompatible Prod-Version wieder verifiziert | Offen |
| Staging-Isolation und erneuter Aufbau | Staging neu aufgebaut und konfiguriert, Prod lief mit derselben Version weiter | Offen |

Weitere Nachweise für 450-2: die Umgebungsprüfungen gezielt gegen eine fehlerhafte Staging-Konfiguration laufen lassen und die richtige Java-Test-ID im Report beobachten. Die manuelle Abnahme zweier Releases mit mindestens einer Ablehnung muss auf Staging durchgeführt und dokumentiert werden.

Quellen: [OpenTofu State-Verschiebung](https://opentofu.org/docs/cli/commands/state/mv/), [GitHub Environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments), [AWS SSM Run Command](https://docs.aws.amazon.com/systems-manager/latest/userguide/walkthrough-cli.html), [S3-Website-Endpunkte](https://docs.aws.amazon.com/AmazonS3/latest/userguide/WebsiteEndpoints.html).
