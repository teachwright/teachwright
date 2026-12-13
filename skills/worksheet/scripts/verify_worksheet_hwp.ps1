# 작업 전용 인스턴스만 사용한다. 보안 모듈 연결 실패 시 문서를 열지 않고 종료한다.
param([Parameter(Mandatory)][string]$InDir)
$ErrorActionPreference = 'Stop'
. (Join-Path $env:LOCALAPPDATA 'HwpAutomationSecurity\Initialize-HwpAutomation.ps1')
$hwp = $null
$result = [ordered]@{ '보안모듈' = $false; '결과' = [ordered]@{} }
$absoluteInput = (Resolve-Path -LiteralPath $InDir).Path
$manifest = Get-Content -LiteralPath (Join-Path $absoluteInput 'manifest.json') -Encoding UTF8 -Raw | ConvertFrom-Json
try {
    $hwp = New-HwpAutomation
    $result['보안모듈'] = $true
    foreach ($entry in $manifest.PSObject.Properties) {
        $filePath = Join-Path $absoluteInput $entry.Value.'파일'
        if (-not $hwp.Open($filePath, 'HWPX', 'forceopen:true;suspendpassword:true')) { throw "열기 실패: $filePath" }
        $row = [ordered]@{ '쪽수' = $hwp.PageCount; '예상쪽수' = $entry.Value.'예상쪽수'; '명세해시' = $entry.Value.'명세해시' }
        $pdfPath = Join-Path $absoluteInput ($entry.Name + '.pdf')
        $row['PDF저장'] = [bool]$hwp.SaveAs($pdfPath, 'PDF', '')
        $copyPath = Join-Path $absoluteInput ($entry.Name + '-재저장.hwpx')
        if (-not $hwp.SaveAs($copyPath, 'HWPX', '')) { throw "저장 실패: $copyPath" }
        $hwp.Clear(1) | Out-Null
        if (-not $hwp.Open($copyPath, 'HWPX', 'forceopen:true;suspendpassword:true')) { throw "재열기 실패: $copyPath" }
        $row['재열기쪽수'] = $hwp.PageCount
        $result['결과'][$entry.Name] = $row
        $hwp.Clear(1) | Out-Null
        Write-Output ("{0}: 예상 {1}쪽, 실측 {2}쪽" -f $entry.Name, $row['예상쪽수'], $row['쪽수'])
    }
} catch {
    $result['오류'] = $_.Exception.Message
    throw
} finally {
    if ($hwp) {
        try { $hwp.Clear(1) | Out-Null } catch {}
        try { $hwp.Quit() } catch {}
        [Runtime.InteropServices.Marshal]::ReleaseComObject($hwp) | Out-Null
    }
    $result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $absoluteInput 'hwp-result.json') -Encoding UTF8
}
