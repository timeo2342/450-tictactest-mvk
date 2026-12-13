param(
    [string] $Region = 'eu-central-1'
)

$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'Use-CloudTools.ps1')

# Verdeckte Eingaben halten die Werte aus Chat, Bildschirm und Shell-History fern.
# Die Variablen gelten nur für diese PowerShell und ihre Kindprozesse.
$values = @{}
foreach ($entry in @(
    @{ Name = 'AWS_ACCESS_KEY_ID'; Prompt = 'aws_access_key_id aus dem gestarteten Learner Lab' },
    @{ Name = 'AWS_SECRET_ACCESS_KEY'; Prompt = 'aws_secret_access_key' },
    @{ Name = 'AWS_SESSION_TOKEN'; Prompt = 'aws_session_token' }
)) {
    $secret = Read-Host $entry.Prompt -AsSecureString
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    try {
        $value = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer).Trim()
        if (-not $value) { throw "$($entry.Name) darf nicht leer sein." }
        $values[$entry.Name] = $value
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
        $secret.Dispose()
    }
}
foreach ($name in $values.Keys) {
    [Environment]::SetEnvironmentVariable($name, $values[$name], 'Process')
}
$values.Clear()
$value = $null
$env:AWS_REGION = $Region
$env:AWS_DEFAULT_REGION = $Region
$env:AWS_PAGER = ''

# Identitätsprüfung ohne Cloud-Ressourcen anzulegen. Keine Schlüssel ausgeben.
aws sts get-caller-identity --query Account --output text --region $Region
if ($LASTEXITCODE -ne 0) {
    foreach ($name in 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_SESSION_TOKEN') {
        [Environment]::SetEnvironmentVariable($name, $null, 'Process')
    }
    throw 'AWS-Anmeldung fehlgeschlagen. Lab starten und aktuelle temporäre Zugangsdaten verwenden.'
}
Write-Host "AWS-Anmeldung geprüft. Region: $Region. Es wurde keine Infrastruktur angelegt."
