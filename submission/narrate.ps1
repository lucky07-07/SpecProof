$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$dest=Join-Path (Get-Location) 'trust\state\film'
$voice=New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice.Rate=0
try {
    $i=0
    foreach ($group in (Get-Content -Raw -Encoding UTF8 submission/narration.json | ConvertFrom-Json)) {
        foreach ($sentence in $group[1..($group.Count-1)]) {
            $voice.SetOutputToWaveFile((Join-Path $dest "voice$i.wav"))
            $voice.Speak($sentence)
            $voice.SetOutputToNull()
            $i++
        }
    }
    Write-Output "Recorded $i captioned lines"
} finally { $voice.Dispose() }
