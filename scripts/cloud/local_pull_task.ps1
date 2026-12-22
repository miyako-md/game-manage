# Current-user scheduled task entry point. No passwords, payload logging or elevation.
$ErrorActionPreference = 'Stop'

function Get-BackupWarning([int]$Code) {
    if ($Code -eq 0) { return $null }
    if ($Code -eq 3) { return '云端超过 30 小时没有新备份，请检查服务器的夜间备份。' }
    return '拉取云端备份失败，请检查网络和计划任务。'
}

function New-BackupToast([string]$Text) {
    $null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
    $xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
    $lines = $xml.GetElementsByTagName('text')
    $null = $lines.Item(0).AppendChild($xml.CreateTextNode('游戏管家备份'))
    $null = $lines.Item(1).AppendChild($xml.CreateTextNode($Text))
    return [Windows.UI.Notifications.ToastNotification]::new($xml)
}

function Show-BackupWarning([int]$Code) {
    $text = Get-BackupWarning $Code
    if (!$text) { return }
    # A failed notification must not hide the exit code.
    try {
        $app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
        [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]::CreateToastNotifier($app).Show((New-BackupToast $text))
    } catch { Write-Output 'local_pull_notification_failed' }
}

# Dot-sourcing loads the functions only.
if ($MyInvocation.InvocationName -eq '.') { return }
try {
    $taskRepo = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
    $taskPython = Join-Path $taskRepo '.venv/Scripts/python.exe'
    if (!(Test-Path -LiteralPath $taskPython -PathType Leaf)) { Show-BackupWarning 2; exit 2 }
    Push-Location -LiteralPath $taskRepo
    try {
        & $taskPython -m scripts.cloud.local_pull --execute
        $taskExitCode = $LASTEXITCODE
    } finally {
        Pop-Location
    }
    Show-BackupWarning $taskExitCode
    exit $taskExitCode
} catch {
    Write-Output 'local_pull_task_failed'
    Show-BackupWarning 2
    exit 2
}
