param(
    [Parameter(Mandatory=$true)]
    [string]$Question,
    [string]$UserId = "analyst-1",
    [string]$ResponseDir = ".\responses"
)

if (-not (Test-Path $ResponseDir)) {
    New-Item -ItemType Directory -Path $ResponseDir -Force | Out-Null
}

$existing = Get-ChildItem "$ResponseDir\response_*.json" -ErrorAction SilentlyContinue
$nextNum = if ($existing) { ($existing.Count + 1) } else { 1 }
$responseFile = "$ResponseDir\response_{0:D3}.json" -f $nextNum

Write-Host "`n Querying RAG..." -ForegroundColor Yellow
Write-Host "   Question: $Question`n"

$body = @{ query = $Question; user_id = $UserId } | ConvertTo-Json

try {
    $response = Invoke-RestMethod -Uri "http://localhost:8000/query" -Method POST -ContentType "application/json" -Body $body
} catch {
    Write-Host "API Error: $_" -ForegroundColor Red
    exit 1
}

Write-Host "=== ANSWER ===" -ForegroundColor Green
Write-Host $response.answer
Write-Host ""
Write-Host "=== SOURCES ===" -ForegroundColor Cyan
$response.source_nodes | ForEach-Object {
    $score = [math]::Round($_.score, 4)
    $src = Split-Path $_.source -Leaf
    Write-Host "  [$score] $src"
}

$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$fullRecord = @{ id=$nextNum; timestamp=$timestamp; user_id=$UserId; question=$Question; answer=$response.answer; sources=$response.source_nodes }
$fullRecord | ConvertTo-Json -Depth 10 | Out-File -FilePath $responseFile -Encoding utf8
Write-Host "`n Saved to $responseFile`n" -ForegroundColor DarkGray
