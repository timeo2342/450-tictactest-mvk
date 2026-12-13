param(
    [Parameter(Mandatory)]
    [ValidateSet('staging', 'prod')]
    [string] $Target,

    [ValidateSet('us-east-1', 'us-west-2')]
    [string] $Region = 'us-east-1',

    [ValidatePattern('^[a-z][a-z0-9-]{1,19}[a-z0-9]$')]
    [string] $Project = 'tictactest'
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$aws = (Get-Command aws -ErrorAction SilentlyContinue).Source
if (-not $aws) {
    $aws = Join-Path $env:LOCALAPPDATA 'Programs\Amazon\AWSCLIV2\aws.exe'
}
if (-not (Test-Path -LiteralPath $aws)) {
    throw 'AWS CLI nicht gefunden.'
}

function Invoke-LabAws {
    param(
        [string[]] $CommandArguments,
        [string] $AcceptError
    )
    $result = @(& $aws @CommandArguments --region $Region --output json --no-cli-pager 2>&1)
    if ($LASTEXITCODE -eq 0) {
        return [pscustomobject]@{ Content = $result -join [Environment]::NewLine; Missing = $false }
    }
    $errorCode = [regex]::Match(($result -join ' '), 'An error occurred \(([^)]+)\)').Groups[1].Value
    if ($AcceptError -and $errorCode -eq $AcceptError) {
        return [pscustomobject]@{ Content = ''; Missing = $true }
    }
    throw "AWS-Befehl $($CommandArguments[0]) $($CommandArguments[1]) fehlgeschlagen ($errorCode)."
}

$id = (Invoke-LabAws -CommandArguments @('sts', 'get-caller-identity')).Content | ConvertFrom-Json
$account = $id.Account
if ($account -notmatch '^\d{12}$') {
    throw 'AWS-Konto konnte nicht bestimmt werden.'
}

foreach ($suffix in 'site', 'delivery') {
    $bucket = "$Project-$Target-$account-$suffix"
    $ownership = @('--bucket', $bucket, '--expected-bucket-owner', $account)
    $head = Invoke-LabAws -CommandArguments (@('s3api','head-bucket') + $ownership) -AcceptError '404'
    if ($head.Missing) {
        $create = @('s3api', 'create-bucket', '--bucket', $bucket)
        if ($Region -ne 'us-east-1') {
            $create += @('--create-bucket-configuration', "LocationConstraint=$Region")
        }
        Invoke-LabAws -CommandArguments $create | Out-Null
    }

    $location = (Invoke-LabAws -CommandArguments (@('s3api','get-bucket-location') + $ownership)).Content | ConvertFrom-Json
    $bucketRegion = if ($location.LocationConstraint) { $location.LocationConstraint } else { 'us-east-1' }
    if ($bucketRegion -ne $Region) {
        throw "Bucket $bucket befindet sich in Region $bucketRegion."
    }

    $tagsResponse = Invoke-LabAws -CommandArguments (@('s3api','get-bucket-tagging') + $ownership) -AcceptError 'NoSuchTagSet'
    $tags = [ordered]@{}
    if (-not $tagsResponse.Missing) {
        foreach ($tag in ($tagsResponse.Content | ConvertFrom-Json).TagSet) {
            $tags[$tag.Key] = $tag.Value
        }
    }
    foreach ($entry in @(@{ Key='Project'; Value=$Project }, @{ Key='Environment'; Value=$Target })) {
        if ($tags.Contains($entry.Key) -and $tags[$entry.Key] -ne $entry.Value) {
            throw "Bucket $bucket hat einen unerwarteten Tag $($entry.Key)."
        }
        $tags[$entry.Key] = $entry.Value
    }
    if (-not $tags.Contains('ManagedBy')) { $tags['ManagedBy'] = 'LearnerLabBootstrap' }
    $tagSet = @{
        TagSet = @($tags.Keys | ForEach-Object { @{ Key = $_; Value = $tags[$_] } })
    } | ConvertTo-Json -Compress
    $tagFile = New-TemporaryFile
    try {
        Set-Content -LiteralPath $tagFile.FullName -Value $tagSet -Encoding utf8
        Invoke-LabAws -CommandArguments (@('s3api','put-bucket-tagging') + $ownership + @('--tagging', "file://$($tagFile.FullName)")) | Out-Null
    } finally {
        Remove-Item -LiteralPath $tagFile.FullName -ErrorAction SilentlyContinue
    }
    Write-Output "Bucket vorbereitet: $bucket"
}
