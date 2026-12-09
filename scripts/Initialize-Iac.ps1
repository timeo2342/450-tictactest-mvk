param(
    [string] $Region = 'eu-central-1',
    [string] $SshCidr
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$keyDirectory = Join-Path $projectRoot '.local\ssh'
$privateKey = Join-Path $keyDirectory 'tictactest-lab'
$variableFile = Join-Path $projectRoot 'infra\terraform.tfvars.json'

if (Test-Path -LiteralPath $variableFile) {
    throw 'infra/terraform.tfvars.json existiert bereits. Vorhandene Werte manuell prüfen; nichts wurde überschrieben.'
}
if (-not $SshCidr) {
    # Nur die öffentliche Quell-IP wird erfragt; keine AWS-Zugangsdaten übertragen.
    $publicIp = (Invoke-RestMethod -Uri 'https://checkip.amazonaws.com' -TimeoutSec 15).Trim()
    $SshCidr = "$publicIp/32"
}
$ip = $null
if (-not $SshCidr.EndsWith('/32') -or
    -not [System.Net.IPAddress]::TryParse(($SshCidr -replace '/32$', ''), [ref]$ip) -or
    $ip.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) {
    throw 'SshCidr muss eine einzelne IPv4-Adresse mit /32 sein.'
}
New-Item -ItemType Directory -Path $keyDirectory -Force | Out-Null
if (-not (Test-Path -LiteralPath $privateKey) -and
    -not (Test-Path -LiteralPath "$privateKey.pub")) {
    # SSH fragt interaktiv nach einer optionalen Passphrase. Nichts wird in AWS angelegt.
    ssh-keygen -t ed25519 -f $privateKey -C 'tictactest-lab'
    if ($LASTEXITCODE -ne 0) { throw 'SSH-Schlüsselerzeugung fehlgeschlagen.' }
}
if (-not (Test-Path -LiteralPath $privateKey) -or
    -not (Test-Path -LiteralPath "$privateKey.pub")) {
    throw 'Schlüsselpaar unvollständig. Vorhandene Dateien wurden nicht überschrieben.'
}
$variables = [ordered]@{
    aws_region = $Region
    project_name = 'tictactest-timeo'
    instance_type = 't3.micro'
    ssh_cidr = $SshCidr
    ssh_public_key_path = "$privateKey.pub".Replace('\', '/')
}
$json = $variables | ConvertTo-Json
[IO.File]::WriteAllText($variableFile, $json, [Text.UTF8Encoding]::new($false))
Write-Host "Lokale Variablen erstellt. SSH-Quelle: $SshCidr. Region: $Region."
Write-Host 'Private Schlüssel und Variablen sind durch .gitignore ausgeschlossen. Noch keine Cloud-Ressourcen angelegt.'
