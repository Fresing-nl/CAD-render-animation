# Task 0876a: how much memory of the graphics card does the heaviest project need? Runs in the owner's PowerShell; changes nothing.
#   irm https://raw.githubusercontent.com/Fresing-nl/CAD-render-animation/main/tasks/0876/card_memory.ps1 | iex
# It asks nvidia-smi (part of the NVIDIA driver) twice a second. Plain ASCII: Windows PowerShell 5.1 reads it in the PC's code page.
function Watch-CardMemory {
    param([string]$Exe = 'nvidia-smi', [int]$Minutes = 12, [int]$StepMs = 500)
    function Ask {
        $line = & $Exe --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader,nounits 2>$null | Select-Object -First 1
        if ("$line" -notmatch '^\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)') { return $null }
        return [pscustomobject]@{ Used = [int]$Matches[1]; Total = [int]$Matches[2]; Busy = [int]$Matches[3] }
    }
    $a = $null
    try { $a = Ask } catch { }
    if (-not $a) { Write-Host 'nvidia-smi does not answer. Tell the lead chat.'; return }
    $first = $a.Used; $top = $a.Used; $worked = 0; $quiet = 0
    $end = (Get-Date).AddMinutes($Minutes)
    Write-Host ''
    Write-Host ("In use now: {0:N1} of {1:N1} GB. WATCHING. Now go to Fresing Render and press Render image." -f ($first / 1024), ($a.Total / 1024))
    while ((Get-Date) -lt $end) {
        Start-Sleep -Milliseconds $StepMs
        $n = $null
        try { $n = Ask } catch { }
        if (-not $n) { continue }
        if ($n.Used -gt $top) { $top = $n.Used; Write-Host ("  highest so far: {0:N1} GB" -f ($top / 1024)) }
        # the render: busy for 5 s and more; over: 15 s of quiet after it
        if ($n.Busy -ge 50) { $worked += $StepMs; $quiet = 0 } else { $quiet += $StepMs }
        if ($worked -lt 5000 -and $quiet -ge 3000) { $worked = 0 }     # a short burst (the view was turned) is no render
        if ($worked -ge 5000 -and $quiet -ge 15000) { break }
    }
    Write-Host ''
    Write-Host 'RESULT card memory (task 0876a)'
    Write-Host ("before the render {0:N1} GB, highest {1:N1} GB, the render itself {2:N1} GB, of {3:N1} GB" -f ($first / 1024), ($top / 1024), (($top - $first) / 1024), ($a.Total / 1024))
    if ($worked -lt 5000) { Write-Host 'NO RENDER SEEN on the card: press Up and Enter to start again, then press Render image.' }
    Write-Host 'Copy these lines into the lead chat.'
}
if (-not $env:FR_NO_START) { Watch-CardMemory }
