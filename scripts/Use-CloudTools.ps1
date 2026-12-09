$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$toolDirectories = @(
    (Join-Path $projectRoot '.tools\opentofu'),
    (Join-Path $env:LOCALAPPDATA 'Programs\Amazon\AWSCLIV2'),
    (Join-Path $env:ProgramFiles 'Amazon\AWSCLIV2')
)
foreach ($directory in $toolDirectories) {
    if ((Test-Path -LiteralPath $directory) -and
        ($env:PATH -split ';') -notcontains $directory) {
        $env:PATH = "$directory;$env:PATH"
    }
}
foreach ($command in 'tofu', 'aws', 'ssh', 'ssh-keygen') {
    if (-not (Get-Command $command -ErrorAction SilentlyContinue)) {
        throw "$command ist nicht verfügbar. Installationsschritte stehen in infra/README.md."
    }
}
tofu version
aws --version
