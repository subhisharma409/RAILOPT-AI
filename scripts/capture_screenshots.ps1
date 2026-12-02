$chrome = "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
$base = "http://127.0.0.1:5173"
$outDir = "C:\Users\compu\OneDrive\Desktop\RAILOPT AI\docs\screenshots"

if (!(Test-Path $outDir)) {
    New-Item -ItemType Directory -Path $outDir -Force
}

$routes = @(
    @{ name = "dashboard-desktop.png"; url = "$base/dashboard"; size = "1280,800" },
    @{ name = "controller-desktop.png"; url = "$base/controller"; size = "1280,800" },
    @{ name = "operations-desktop.png"; url = "$base/operations"; size = "1280,800" },
    @{ name = "passengers-desktop.png"; url = "$base/passengers"; size = "1280,800" },
    @{ name = "optimization-desktop.png"; url = "$base/optimization"; size = "1280,800" },
    @{ name = "predictive-desktop.png"; url = "$base/predictive-intelligence"; size = "1280,800" },
    @{ name = "maintenance-desktop.png"; url = "$base/maintenance"; size = "1280,800" },
    @{ name = "network-desktop.png"; url = "$base/network"; size = "1280,800" },
    @{ name = "datasets-desktop.png"; url = "$base/datasets"; size = "1280,800" },
    @{ name = "analytics-desktop.png"; url = "$base/analytics"; size = "1280,800" },
    @{ name = "settings-desktop.png"; url = "$base/settings"; size = "1280,800" },
    @{ name = "mobile-view.png"; url = "$base/controller"; size = "390,844" },
    @{ name = "datasets-mobile.png"; url = "$base/datasets"; size = "390,844" },
    @{ name = "optimization-mobile.png"; url = "$base/optimization"; size = "390,844" },
    @{ name = "predictive-mobile.png"; url = "$base/predictive-intelligence"; size = "390,844" }
)

foreach ($r in $routes) {
    $outPath = Join-Path $outDir $r.name
    Write-Host "Capturing $($r.name) from $($r.url)..."
    Start-Process -FilePath $chrome -ArgumentList "--headless=new", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=4000", "--screenshot=`"$outPath`"", "--window-size=$($r.size)", $r.url -Wait
}

Write-Host "All screenshots captured successfully."
