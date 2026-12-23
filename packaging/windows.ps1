$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$version = (Get-Content VERSION -Raw).Trim()
$compiler = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (!(Test-Path -LiteralPath $compiler)) {
    choco install innosetup --no-progress -y
    if ($LASTEXITCODE) { throw 'Cannot install Inno Setup' }
}
& $compiler "/DAppVersion=$version" packaging\windows.iss
if ($LASTEXITCODE) { throw 'Installer compilation failed' }
$installer = Get-Item "release\Jilu-$version-Windows-x64-Setup.exe"
$target = Join-Path $env:RUNNER_TEMP 'Jilu test install'
$install = Start-Process -WindowStyle Hidden -FilePath $installer.FullName -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=`"$target`"" -Wait -PassThru
if ($install.ExitCode) { throw 'Silent installation failed' }
$test = Start-Process -WindowStyle Hidden -FilePath "$target\Jilu.exe" -ArgumentList '--self-test' -PassThru
if (!$test.WaitForExit(90000) -or $test.ExitCode -ne 0) {
    Get-Content self-test-error.log -ErrorAction SilentlyContinue
    throw 'Installed application self-test failed'
}
Write-Output 'Installed application passed HTTP, UI and media tests'
