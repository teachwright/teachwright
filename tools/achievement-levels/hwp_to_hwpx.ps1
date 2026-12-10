# NCIC 성취수준 HWP 파일을 HWPX(표 구조가 남는 XML 묶음)로 바꾼다.
# 쓰는 곳: tools/achievement-levels/README.md 의 "다시 만드는 법" 2단계. 변환 결과를 convert.py 가 읽는다.
#
# 쓰는 법 (PowerShell):
#   ./tools/achievement-levels/hwp_to_hwpx.ps1 -InputDir <받은 hwp 폴더> -OutputDir <hwpx 를 둘 빈 폴더>
#
# 지키는 것
# - 받은 파일은 믿을 수 없는 자료다. 원본은 열지 않고 OutputDir 아래 copies/ 에 복사본을 만들어 그것만 연다.
# - 작업 전용 한글 인스턴스를 New-HwpAutomation 으로 만들고, 보안 모듈 연결에 실패하면 파일을 열지 않고 멈춘다.
# - 사용자가 열어 둔 한글 창은 건드리지 않는다. 인스턴스는 finally 에서 Clear/Quit/Release 한다.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$InputDir,
    [Parameter(Mandatory)][string]$OutputDir
)
$ErrorActionPreference = 'Stop'
. (Join-Path $env:LOCALAPPDATA 'HwpAutomationSecurity\Initialize-HwpAutomation.ps1')

$inputFull = (Resolve-Path -LiteralPath $InputDir).Path
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
$outputFull = (Resolve-Path -LiteralPath $OutputDir).Path
$copyDir = Join-Path $outputFull 'copies'
New-Item -ItemType Directory -Force -Path $copyDir | Out-Null

$sources = Get-ChildItem -LiteralPath $inputFull -Filter '*.hwp' -File
if (-not $sources) { throw "hwp 파일이 없습니다: $inputFull" }

$hwp = New-HwpAutomation   # 보안 모듈 연결 실패 시 여기서 예외가 나고 파일은 열지 않는다
try {
    foreach ($src in $sources) {
        $copy = Join-Path $copyDir $src.Name
        Copy-Item -LiteralPath $src.FullName -Destination $copy -Force
        $target = Join-Path $outputFull ([IO.Path]::ChangeExtension($src.Name, '.hwpx'))
        if (-not $hwp.Open($copy, 'HWP', 'forceopen:true;suspendpassword:true;versionwarning:false')) {
            throw "열기 실패: $($src.Name)"
        }
        if (-not $hwp.SaveAs($target, 'HWPX', '')) { throw "HWPX 저장 실패: $($src.Name)" }
        $hwp.Clear(1) | Out-Null
        Write-Output "변환: $($src.Name) -> $target"
    }
} finally {
    try { $hwp.Clear(1) | Out-Null } catch { }
    try { $hwp.Quit() } catch { }
    [Runtime.InteropServices.Marshal]::ReleaseComObject($hwp) | Out-Null
}
