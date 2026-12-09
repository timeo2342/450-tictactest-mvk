# IaC-Grundlagenauftrag: EC2 mit OpenTofu

Diese Konfiguration bereitet die leere EC2-Instanz für den späteren Cloud-Auftrag
vor. Sie installiert noch keine Web-Konsole und deployt noch kein TicTacTest-JAR.

## Aufbau und Entscheidungen

- AWS-Region: `eu-central-1` (Frankfurt), vom Projektverantwortlichen ausgewählt.
- Instanz: `t3.micro`, alternativ `t2.micro`; Amazon Linux 2023 auf x86_64.
- Netzwerk: vorhandene Standard-VPC und eines ihrer Standard-Subnetze.
  Deren Internet-Gateway und öffentliche Route müssen vorhanden sein.
- Eigene Security Group: eingehend nur SSH/22 von der eigenen IPv4 als `/32`.
- SSH-Schlüsselpaar: lokal erzeugt; nur der Public Key wird bei AWS registriert.
- Root-Disk: 8 GiB gp3, verschlüsselt, beim Löschen der Instanz ebenfalls löschen.
- Öffentliche IP, DNS-Name, Instanz-ID, AMI-ID und SSH-Befehl als Outputs.
- Kein IAM-Benutzer, keine neue IAM-Rolle, kein kostenpflichtiges NAT-Gateway.

Die Region und die Instanztypen müssen vom **Learner Lab** erlaubt sein.
Frankfurt in der Konsole auswählen zu können beweist noch keine Berechtigung
zum Erstellen von Ressourcen. Bei `AccessDenied` die Lab-Vorgaben prüfen und
die Region nicht ohne Abstimmung ändern.

## Werkzeuge auf Windows

OpenTofu, AWS CLI v2 und Windows OpenSSH werden benötigt.
Die offiziellen Installationsanleitungen sind unten verlinkt.

OpenTofu kann mit `winget install --exact --id OpenTofu.Tofu` installiert werden,
sofern die Windows-Richtlinien winget erlauben. Alternativ gibt es die offizielle
Standalone-ZIP-Datei; die lokale Ablage dieses Projekts ist `.tools/opentofu/`.
Für AWS CLI gibt es einen offiziellen, signierten Installer für den aktuellen
Benutzer. Keine Signaturprüfungen oder Unternehmensrichtlinien abschalten.

Im Projektterminal:

```powershell
.\scripts\Use-CloudTools.ps1
```

Das Skript ergänzt bekannte lokale Werkzeugpfade nur in der aktuellen Shell.

## 1. AWS Learner Lab starten und anmelden

Im Kurs `324 HS26 IAC` das Lab starten. Unter den AWS-Details werden temporäre
CLI-Zugangsdaten angezeigt. Nicht die Login-Daten des persönlichen AWS-Kontos
verwenden. Die drei Werte nur in die verdeckten lokalen Eingabeaufforderungen
einfügen, niemals in Git-Dateien, Chat oder Screenshots.

```powershell
.\scripts\Connect-LearnerLab.ps1 -Region eu-central-1
```

Das Skript fragt Access Key, Secret Key und Session Token einzeln ab und prüft
mit `aws sts get-caller-identity` die Anmeldung. Die Werte bleiben nur in der
aktuellen PowerShell-Prozessumgebung. Nach Ablauf der Lab-Sitzung erneut anmelden.
Eine funktionierende Browser-Anmeldung allein richtet die lokale CLI nicht ein.

## 2. SSH-Schlüsselpaar und lokale Variablen vorbereiten

```powershell
.\scripts\Initialize-Iac.ps1 -Region eu-central-1
```

Das Skript ermittelt die öffentliche IPv4 über `checkip.amazonaws.com`, erzeugt
unter `.local/ssh/` einen Ed25519-Schlüssel und schreibt eine ignorierte
`infra/terraform.tfvars.json`. Die optionale Passphrase wird von `ssh-keygen`
abgefragt. Vorhandene Schlüssel oder Variablendateien werden nicht überschrieben.

Falls die automatische IP-Ermittlung nicht funktioniert:

```powershell
.\scripts\Initialize-Iac.ps1 -Region eu-central-1 -SshCidr 'DEINE-OEFFENTLICHE-IP/32'
```

Alternativ `terraform.tfvars.example` nach `terraform.tfvars` kopieren und die
Werte manuell ersetzen. Nur **eine** lokale Variablendatei verwenden, damit
sich `.tfvars` und `.tfvars.json` nicht unbemerkt überschreiben.
Bei Wechsel von WLAN, VPN oder Internetanschluss `ssh_cidr` aktualisieren.

## 3. Initialisieren, prüfen, planen

Alle folgenden Befehle werden im Repository-Hauptordner ausgeführt:

```powershell
tofu -chdir=infra init
tofu -chdir=infra fmt -check
tofu -chdir=infra validate
tofu -chdir=infra plan -out=iac.tfplan
```

`init` installiert den AWS-Provider. `validate` prüft die Konfiguration;
es beweist noch keinen funktionierenden AWS-Zugriff. `plan` liest vorhandene
Infrastruktur und zeigt die vorgesehenen Änderungen an, ohne sie anzuwenden.

Für eine frische Umgebung sind fünf neue Ressourcen zu erwarten:
Public-Key-Registrierung, Security Group, SSH-Regel, ausgehende Regel und EC2.
Standard-VPC, Subnetze und AMI werden nur gelesen, nicht neu erstellt.
Vor dem Anwenden insbesondere Region, Instanztyp, SSH-Quelle und alle
Lösch-/Ersetzungsaktionen kontrollieren.

## 4. Geprüften Plan anwenden und SSH testen

```powershell
tofu -chdir=infra apply iac.tfplan
tofu -chdir=infra output
tofu -chdir=infra output -raw ssh_command
```

Den ausgegebenen SSH-Befehl selbst ausführen. Beim ersten Verbindungsaufbau den
Host-Key-Fingerprint mit der Instanz abgleichen; die Host-Key-Prüfung nicht
abschalten. Amazon Linux verwendet den Benutzer `ec2-user`.
In der SSH-Sitzung zum Nachweis beispielsweise ausführen:

```bash
whoami
cat /etc/os-release
exit
```

Das erstmalige Booten kann kurz dauern. Wenn SSH nicht erreichbar ist: eigene
öffentliche IP, Lab-Berechtigungen, Instanzstatus, öffentliche IP und
Internetroute des Subnetzes prüfen. Keine pauschale Freigabe von SSH für alle IPs.

Die AMI-Suche verwendet zunächst das neueste passende AWS-Image. Für weitere
reproduzierbare Läufe den Output `ami_id` in der lokalen Variablendatei als
`ami_id` festlegen. Eine neue AMI kann sonst einen Instanzersatz auslösen.

## 5. State, Git und Kostenkontrolle

Der lokale `terraform.tfstate` ordnet die Konfiguration den tatsächlich
erstellten Ressourcen zu. Er wird für spätere Änderungen und das kontrollierte
Löschen benötigt. Nicht löschen, um eine Umgebung vermeintlich zurückzusetzen.

| In Git | Nur lokal, nicht in Git |
|---|---|
| `.tf`-Dateien, Beispielvariablen, Dokumentation | State und State-Backups |
| `.terraform.lock.hcl` für feste Provider-Versionen | `.terraform/`, gespeicherte Pläne |
| Skripte ohne Zugangsdaten | echte `.tfvars`, Zugangsdaten, SSH-Schlüsselpaar |

Die Ignore-Regeln schliessen diese lokalen Dateien aus. Vor einem späteren
Commit zusätzlich den tatsächlichen Diff prüfen. Für ein gemeinsames oder
automatisches Deployment wird später ein geschützter, gemeinsamer State benötigt;
dieses Einstiegssetup ist noch nicht für parallele CI-Apply-Läufe ausgelegt.

Kostenkontrolle: kleine Instanz wählen, keine unnötigen Dienste anlegen, nach
Tests Ressourcen kontrolliert entfernen und das Lab-Budget beobachten. Instanzen,
EBS-Speicher und öffentliche IPv4-Adressen können Kosten beziehungsweise
Lab-Budget verbrauchen. Ein Instanz-Stopp entfernt nicht automatisch alle
weiter berechneten Ressourcen. Preise sind regional und zeitabhängig; vor dem
Test die aktuelle AWS-Kalkulation beziehungsweise Lab-Anzeige prüfen.

Aufräumen mit einem vorher prüfbaren Löschplan:

```powershell
tofu -chdir=infra plan -destroy -out=destroy.tfplan
tofu -chdir=infra apply destroy.tfplan
```

`tofu destroy` ist die interaktive Kurzform. Die bestehende Standard-VPC wird
dabei nicht gelöscht, weil sie nur eine Datenquelle ist. Den privaten lokalen
SSH-Schlüssel verwaltet OpenTofu ebenfalls nicht.

## Abgabenachweise und noch offene Schritte

- [x] AWS-Lab-Zugang vom Projektverantwortlichen bestätigt.
- [x] Konfiguration mit Provider, Ressourcen, Variablen und Outputs vorbereitet.
- [ ] `init`, `validate` und Plan erfolgreich mit lokal verfügbaren Werkzeugen.
- [ ] EC2 tatsächlich erstellt und SSH-Zugriff mit eigenem Schlüssel geprüft.
- [ ] Eigene kurze Begriffserklärungen und Reflexion ergänzt.
- [ ] Lab-Budget/Kosten überprüft und Testressourcen kontrolliert entfernt oder ihr Weiterbetrieb dokumentiert.

Die offenen Punkte erst nach tatsächlicher Durchführung abhaken. Dieses Dokument
behauptet weder eine bereits laufende Instanz noch einen erfolgreichen SSH-Test.

## Grundbegriffe und Ausblick

- **IaC:** gewünschte Infrastruktur als versionierbare Konfiguration beschreiben.
- **OpenTofu / Terraform:** verwandte deklarative Werkzeuge; hier wird OpenTofu genutzt.
- **Provider:** AWS-Schnittstelle, die die API-Aufrufe für Ressourcen übernimmt.
- **Resource:** ein von der Konfiguration verwaltetes Objekt, z.B. die EC2-Instanz.
- **Variable:** veränderbarer Eingabewert, z.B. Region, Instanztyp oder erlaubte SSH-IP.
- **Output:** gezielt ausgegebener Wert, z.B. die öffentliche IP.
- **State:** Zuordnung zwischen Konfiguration und bereits vorhandenen Ressourcen.

Für den späteren TicTacTest-Auftrag kommen Web-Konsole, Laufzeit und Deployment
hinzu. In einer grösseren Pipeline wären dev/staging/prod durch getrennte
Konfigurationen beziehungsweise States voneinander isoliert. Änderungen an
Infrastruktur werden geplant; Anwendungsänderungen aktualisieren gezielt das
Release-Artefakt. Ein Plan oder Dateifilter allein ersetzt noch keinen
funktionierenden, zustandsbewussten Deployment-Prozess.

## Quellen

- [OpenTofu installieren](https://opentofu.org/docs/intro/install/windows/)
- [OpenTofu-CLI](https://opentofu.org/docs/cli/commands/)
- [AWS CLI installieren](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
- [Temporäre AWS-Zugangsdaten](https://docs.aws.amazon.com/cli/latest/userguide/cli-authentication-short-term.html)
- [Amazon Linux 2023 auf EC2](https://docs.aws.amazon.com/linux/al2023/ug/ec2.html)
- [AWS-Key-Pair-Resource](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/key_pair)
- [AWS Pricing Calculator](https://calculator.aws/)
