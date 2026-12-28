param(
    [Parameter(Mandatory=$true)][string]$Installer,
    [Parameter(Mandatory=$true)][string]$Payload,
    [Parameter(Mandatory=$true)][string]$Fixture,
    [Parameter(Mandatory=$true)][string]$ExpectedSourceCommit,
    [Parameter(Mandatory=$true)][string]$Version,
    # Folder with the earlier releases' copies of the retired files (lua\playlist\...).
    [Parameter(Mandatory=$true)][string]$RetiredFiles,
    [switch]$LifecycleOnly
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (-not $PSScriptRoot.StartsWith('C:\Coordinator\Work', [StringComparison]::OrdinalIgnoreCase) -or
    -not (Test-Path -LiteralPath 'C:\Coordinator\Tools')) {
    throw 'This verifier must run only in its owned Coordinator Sandbox mapping.'
}
if ($ExpectedSourceCommit -notmatch '^[0-9a-f]{40}$' -or $Version -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid release binding' }
$work = Join-Path $PSScriptRoot 'installer-acceptance'
if (Test-Path -LiteralPath $work) { throw 'Preserve the original guest outcome before another invocation' }
New-Item -ItemType Directory -Path $work | Out-Null
$installation = Join-Path $work 'installed with spaces'
$original = Join-Path $work 'original-vlc'
$registration = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\ModernVLCFork'
$manifest = Get-Content -LiteralPath (Join-Path $Payload 'FILE-MANIFEST.json') -Raw | ConvertFrom-Json
if ($manifest.source_commit -ne $ExpectedSourceCommit -or $manifest.version -ne $Version) { throw 'Payload release identity mismatch' }
$record = [ordered]@{ passed=$false; lifecycle_passed=$false; playback_qualified=$false;
    source_commit=$ExpectedSourceCommit; version=$Version; events=@(); lifecycle_only=[bool]$LifecycleOnly;
    scope='Owned headless guest; per-user installation; lifecycle-only mode cannot qualify playback or the complete installer' }
$resultPath = Join-Path $work 'result.json'

function Save-Record {
    $record | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $resultPath -Encoding UTF8
}
function Invoke-OwnedProcess([string]$Executable, [string[]]$Arguments, [string]$Label) {
    $record.events += [ordered]@{ label=$Label; executable=$Executable; arguments=$Arguments; state='starting-owned-process-tree' }
    Save-Record
    # Start-Process -Wait waits for descendants, including NSIS's temporary
    # uninstaller process. WaitForExit on its original parent alone does not.
    $process = Start-Process -FilePath $Executable -ArgumentList $Arguments -PassThru -Wait -WindowStyle Hidden
    $process.Refresh()
    $record.events[-1].pid = $process.Id
    $record.events[-1].state = 'exited'
    $record.events[-1].exit_code = $process.ExitCode
    Save-Record
    return $process.ExitCode
}
function Assert-Payload([string]$Directory=$installation) {
    foreach ($row in $manifest.files) {
        $path = Join-Path $Directory $row.path
        $item = Get-Item -LiteralPath $path
        if ($item.Length -ne $row.bytes -or (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $row.sha256) {
            throw "Installed payload differs: $($row.path)"
        }
    }
    $copiedManifest = Join-Path $Directory 'FILE-MANIFEST.json'
    if ((Get-FileHash -LiteralPath $copiedManifest).Hash -ne (Get-FileHash -LiteralPath (Join-Path $Payload 'FILE-MANIFEST.json')).Hash) { throw 'Installed manifest differs' }
    $entry = Get-ItemProperty -LiteralPath $registration
    if ($entry.InstallLocation -ne $Directory) { throw 'Fork registration has wrong installation' }
    $expectedCommand = '"' + (Join-Path $Directory 'uninstall.exe') + '"'
    $record.registered_uninstaller = [ordered]@{
        actual=$entry.UninstallString; quiet=$entry.QuietUninstallString; expected=$expectedCommand
    }
    if ($entry.UninstallString -ne $expectedCommand -or
        $entry.QuietUninstallString -ne ($expectedCommand + ' /S') -or
        $entry.QuietUninstallString -cnotmatch '^".+" /S$') {
        throw 'Registered uninstaller commands do not target the owned quoted executable'
    }
}
function Invoke-RegisteredUninstaller([string]$Directory, [string]$Label) {
    $command = (Get-ItemProperty -LiteralPath $registration).QuietUninstallString
    $parsed = [regex]::Match($command, '^"([^"]+)" (/S)$')
    if (-not $parsed.Success -or $parsed.Groups[1].Value -ne (Join-Path $Directory 'uninstall.exe')) {
        throw 'Refuse a registered command outside the owned installation'
    }
    return Invoke-OwnedProcess $parsed.Groups[1].Value @($parsed.Groups[2].Value) $Label
}
function Get-ProfileHashes {
    $profile = Join-Path $installation 'portable'
    $values = [ordered]@{}
    Get-ChildItem -LiteralPath $profile -File -Recurse | Sort-Object FullName | ForEach-Object {
        $values[$_.FullName.Substring($profile.Length)] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
    }
    return ($values | ConvertTo-Json -Compress)
}

try {
    New-Item -ItemType Directory -Path $original | Out-Null
    $sentinel = Join-Path $original 'vlc.exe'
    [IO.File]::WriteAllText($sentinel, 'Unrelated original VLC sentinel')
    $sentinelHash = (Get-FileHash -LiteralPath $sentinel).Hash
    $rejected = Invoke-OwnedProcess $Installer @('/S', "/D=$original") 'reject-original-vlc'
    if ($rejected -eq 0 -or (Get-FileHash -LiteralPath $sentinel).Hash -ne $sentinelHash -or
        @(Get-ChildItem -LiteralPath $original -File).Count -ne 1) { throw 'Another VLC installation was not preserved/rejected' }
    if (Test-Path -LiteralPath $registration) { throw 'Rejected install created a registration' }
    if ((Invoke-OwnedProcess $Installer @('/S', "/D=$installation") 'install') -ne 0) { throw 'Installer failed' }
    Assert-Payload
    $engines = if ($LifecycleOnly) { @() } else { @('vlc', 'mpv') }
    foreach ($engine in $engines) {
        $log = Join-Path $work "$engine-native.log"
        $arguments = @("--qt-playback-engine=$engine", '--intf=qt', '--no-one-instance', '--no-media-library',
            '--restore-playback-pos=0', '--no-save-recentplay', '--no-qt-privacy-ask', '--no-qt-updates-notif',
            '--no-metadata-network-access', '--no-qt-video-autoresize', '--no-video-title-show',
            '--no-audio', '--avcodec-hw=none', '--play-and-exit', '--file-logging', '--log-verbose=2', "--logfile=$log", $Fixture)
        if ((Invoke-OwnedProcess (Join-Path $installation 'vlc.exe') $arguments "$engine-playback") -ne 0) { throw "$engine native exit failed" }
        $text = Get-Content -LiteralPath $log -Raw
        $required = if ($engine -eq 'mpv') { @('MPV picture presented', 'MPV natural EOF reached', 'MPV native resources released', 'QApp exec() finished') }
                    else { @('Received first picture', 'EOF reached', 'QApp exec() finished') }
        foreach ($message in $required) { if (-not $text.Contains($message)) { throw "$engine missing native evidence: $message" } }
        if ($text -match 'cannot load plug-in|could not load module|TypeError:|ReferenceError:|Binding loop detected') { throw "$engine plugin/QML failure" }
    }
    [IO.File]::WriteAllText((Join-Path $installation 'portable\preserve-user-settings.txt'), 'owned preserved profile sentinel')
    [IO.File]::WriteAllText((Join-Path $installation 'keep-user.txt'), 'owned extra user file')
    [IO.File]::WriteAllText((Join-Path $installation 'plugins\keep-user-plugin.txt'), 'owned extra user plugin')
    $before = Get-ProfileHashes
    # Fresh installations never contain a retired file. An upgrade removes the
    # copy an earlier release shipped and keeps one the user changed.
    $retired = @(Get-ChildItem -LiteralPath $RetiredFiles -File -Recurse | ForEach-Object { $_.FullName.Substring($RetiredFiles.TrimEnd('\').Length + 1) } | Sort-Object)
    if ($retired.Count -lt 2) { throw 'Retired file copies are missing' }
    foreach ($name in $retired) {
        if (Test-Path -LiteralPath (Join-Path $installation $name)) { throw "Fresh install contains a retired file: $name" }
    }
    function Restore-RetiredFiles {
        foreach ($name in $retired) { Copy-Item -LiteralPath (Join-Path $RetiredFiles $name) -Destination (Join-Path $installation $name) -Force }
    }
    # The last one is in use and cannot be deleted: the upgrade must fail and leave every file.
    Restore-RetiredFiles
    $lock = [IO.File]::Open((Join-Path $installation $retired[-1]), 'Open', 'Read', 'Read')
    try {
        if ((Invoke-OwnedProcess $Installer @('/S', "/D=$installation") 'upgrade-with-locked-file') -eq 0) { throw 'Upgrade ignored a retired file it could not delete' }
    } finally { $lock.Dispose() }
    foreach ($name in $retired) {
        if ((Get-FileHash -LiteralPath (Join-Path $installation $name)).Hash -ne (Get-FileHash -LiteralPath (Join-Path $RetiredFiles $name)).Hash) { throw "Refused upgrade changed: $name" }
    }
    Assert-Payload
    if ((Get-ProfileHashes) -ne $before) { throw 'Refused upgrade changed portable user data' }
    $record.locked_retired_file_stops_upgrade = $true
    # Change the last one by adding to it, then the first one without changing its length.
    foreach ($changedName in $retired[-1], $retired[0]) {
        Restore-RetiredFiles
        $changedRetired = Join-Path $installation $changedName
        $bytes = [IO.File]::ReadAllBytes($changedRetired)
        if ($changedName -eq $retired[0]) { $bytes[-1] = $bytes[-1] -bxor 1 } else { $bytes += [byte]33 }
        [IO.File]::WriteAllBytes($changedRetired, $bytes)
        $changedHash = (Get-FileHash -LiteralPath $changedRetired).Hash
        if ((Invoke-OwnedProcess $Installer @('/S', "/D=$installation") 'upgrade') -ne 0) { throw 'Upgrade failed' }
        Assert-Payload
        if ((Get-ProfileHashes) -ne $before) { throw 'Upgrade changed portable user data' }
        foreach ($name in $retired | Where-Object { $_ -ne $changedName }) {
            if (Test-Path -LiteralPath (Join-Path $installation $name)) { throw "Upgrade kept a retired file: $name" }
        }
        if ((Get-FileHash -LiteralPath $changedRetired).Hash -ne $changedHash) { throw 'Upgrade touched a changed file' }
    }
    $record.retired_files_removed = $true
    $record.changed_retired_file_preserved = $true
    $newer = Join-Path $work 'newer installation with spaces'
    if ((Invoke-OwnedProcess $Installer @('/S', "/D=$newer") 'second-installation') -ne 0) { throw 'Second installation failed' }
    Assert-Payload $newer
    if ((Invoke-OwnedProcess (Join-Path $installation 'uninstall.exe') @('/S') 'uninstall') -ne 0) { throw 'Uninstall failed' }
    foreach ($row in $manifest.files) { if (Test-Path -LiteralPath (Join-Path $installation $row.path)) { throw "Uninstall retained shipped file: $($row.path)" } }
    Assert-Payload $newer
    if (Test-Path -LiteralPath (Join-Path $installation 'uninstall.exe')) { throw 'Uninstall retained its executable' }
    if ((Get-ProfileHashes) -ne $before) { throw 'Uninstall changed portable user data' }
    foreach ($name in @('keep-user.txt', 'plugins\keep-user-plugin.txt')) {
        if (-not (Test-Path -LiteralPath (Join-Path $installation $name))) { throw "Uninstall removed extra data: $name" }
    }
    if ((Get-FileHash -LiteralPath $sentinel).Hash -ne $sentinelHash) { throw 'Unrelated VLC changed' }
    if ((Invoke-RegisteredUninstaller $newer 'uninstall-current-registered-command') -ne 0) { throw 'Current installation uninstall failed' }
    $record.registered_uninstaller_used = $true
    if (Test-Path -LiteralPath $registration) { throw 'Current uninstall retained its registration' }
    if (Test-Path -LiteralPath (Join-Path $newer 'vlc.exe')) { throw 'Current uninstall retained its program' }
    $record.lifecycle_passed = $true
    $record.playback_qualified = -not $LifecycleOnly
    $record.passed = $record.playback_qualified
    $record.portable_profile_preserved = $true
    $record.extra_user_files_preserved = $true
    $record.original_vlc_preserved = $true
    $record.newer_install_registration_preserved = $true
} catch {
    $record.failure = $_.Exception.ToString()
    throw
} finally {
    Save-Record
}
