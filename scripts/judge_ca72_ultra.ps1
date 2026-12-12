# Capture on the recorded origin/main revision plus this new example. Run the judge
# on each candidate before reviewing and committing the source diff and ledger.
param(
    [ValidateSet('capture', 'judge', 'baseline-evidence')] [string]$Mode = 'judge',
    [ValidateSet('screen','full')] [string]$Tier = 'screen',
    [string]$BaselinePrefix,
    [Parameter(Mandatory)] [string]$Label
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$Base = 'bd7f5ad8082c73f67ca5702effa574dd42316102'
$Slug = 'ca72'
$Package = 'ca72-plugin'
$ExpectedRenders = 21
$Source = @('crates/ca72/src/*','crates/ca72-plugin/src/engine.rs')
$Harness = "crates/$Package/examples/ultra_bench.rs"
$Script = "scripts/judge_${Slug}_ultra.ps1"
$Manifest = "scripts/ultra_goldens_${Slug}.sha256"
$Baseline = "scripts/ultra_baseline_${Slug}.json"
$Goldens = ".goldens/$Slug"
$Results = 'results.tsv'
$env:CARGO_BUILD_JOBS = '4'
$env:RUST_TEST_THREADS = '4'

function Invoke-Checked {
    param([string]$Program, [string[]]$Arguments)
    $output = & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited $LASTEXITCODE" }
    $output
}

function Read-Field([string]$Line, [string]$Field) {
    if ($Line -match "(?:^|\s)$([regex]::Escape($Field))=(\S+)") { return $Matches[1] }
    throw "Missing $Field in $Line"
}

function Read-Manifest {
    Get-ChildItem -LiteralPath $Goldens -File |
        Where-Object Extension -in '.f32','.subnormal' |
        Sort-Object Name |
        ForEach-Object {
            '{0}  {1}' -f (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(), $_.Name
        }
}

function Invoke-Build {
    & cargo build --locked --release -p $Package --example ultra_bench
    if ($LASTEXITCODE -ne 0) { throw 'Benchmark build failed' }
}

function Invoke-LoggedCargo([string]$Name, [string[]]$Arguments) {
    $path = Join-Path $Goldens "$Name.log"
    & cargo @Arguments 2>&1 | ForEach-Object { "$_" } | Set-Content -LiteralPath $path
    $LASTEXITCODE
}

function Read-Suites([string]$Path, [int]$ExitCode) {
    $suites = @{}
    $failures = @()
    $entry = ''
    $tests = @(0, 0, 0)
    $buildFailed = $false
    foreach ($line in [IO.File]::ReadLines((Resolve-Path -LiteralPath $Path))) {
        if ($line -cmatch '^\s*(Running|Doc-tests)\s+(.+)$') {
            $entry = $Matches[2].Replace('\','/') -replace '-[a-f0-9]{16}(?=\.exe|\))', ''
        } elseif ($line -cmatch '^test (\S+) \.\.\. FAILED$') {
            $failures += "$entry :: $($Matches[1])"
        } elseif ($line -cmatch '^test result: \w+\. (\d+) passed; (\d+) failed; (\d+) ignored') {
            if (-not $entry) { throw 'Test summary has no target' }
            $suites[$entry] = @([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
            for ($i = 0; $i -lt 3; $i++) { $tests[$i] += [int]$Matches[$i + 1] }
        } elseif ($line -cmatch '^error\[|^error: (?!test failed|\d+ targets? failed)') {
            $buildFailed = $true
        }
    }
    if ($buildFailed -or $tests[0] -eq 0 -or $failures.Count -ne $tests[1] -or ($ExitCode -ne 0 -and $tests[1] -eq 0)) {
        throw "Workspace suite did not run to completion. Exit $ExitCode. Counts $tests. Build failure $buildFailed."
    }
    @{ suites = $suites; failures = @($failures | Sort-Object); tests = $tests }
}

function Read-Lints([string]$Path, [string]$StderrPath, [int]$ExitCode) {
    if ($ExitCode -ne 0) { throw "Workspace Clippy did not finish. Exit $ExitCode." }
    $lints = @{}
    $root = (Get-Location).Path.Replace('\','/')
    foreach ($line in [IO.File]::ReadLines((Resolve-Path -LiteralPath $Path))) {
        if (-not $line.StartsWith('{"reason":"compiler-message"')) { continue }
        $item = ConvertFrom-Json -InputObject $line
        if ($item.message.level -ne 'warning') { continue }
        $primary = @($item.message.spans | Where-Object is_primary | Select-Object -First 1)
        $path = if ($primary.Count) { $primary[0].file_name.Replace('\','/').Replace("$root/",'') } else { '' }
        # Rust's own sources can live under a different home or toolchain on each host.
        $path = $path -replace '^.*?/rustlib/src/rust/library/', 'rust/library/'
        $key = "$($item.target.name) | $path | $($item.message.code.code) | $($item.message.message)"
        $lints[$key] = 1 + [int]$lints[$key]
    }
    foreach ($line in [IO.File]::ReadLines((Resolve-Path -LiteralPath $StderrPath))) {
        if ($line -cmatch '^warning: ' -and $line -cnotmatch ' generated \d+ warnings?') {
            $key = $line.Replace('\','/').Replace("$root/",'')
            $lints[$key] = 1 + [int]$lints[$key]
        }
    }
    $lints
}

Set-Location (Invoke-Checked git @('rev-parse', '--show-toplevel'))
$exe = './target/release/examples/ultra_bench'
if ($IsWindows) { $exe += '.exe' }
# Build overrides can change the measured program. Use the checkout's pinned configuration.
$overrides = @('RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','RUSTC','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER','CARGO_TARGET_DIR','RUSTUP_TOOLCHAIN')
$overrides += @(Get-ChildItem env: | Where-Object Name -match '^CARGO_(BUILD_|PROFILE_|TARGET_)' | ForEach-Object Name)
foreach ($key in $overrides) {
    if ($key -ne 'CARGO_BUILD_JOBS') { [Environment]::SetEnvironmentVariable($key, [NullString]::Value, 'Process') }
}
$toolchain = @(Invoke-Checked rustc @('-vV'))
if ($Mode -eq 'baseline-evidence') {
    if (-not $BaselinePrefix -or (Invoke-Checked git @('rev-parse','HEAD')) -ne $Base) { throw 'Need the baseline logs and captured base HEAD' }
    $status = Get-Content -Raw -LiteralPath "${BaselinePrefix}_exit.txt"
    if ($status -notmatch 'test=(\d+) clippy=(\d+)') { throw 'Missing baseline tool exits' }
    $testExit, $lintExit = [int]$Matches[1], [int]$Matches[2]
    $baseToolchain = @(Get-Content -LiteralPath "${BaselinePrefix}_toolchain.log")
    if (Compare-Object $toolchain $baseToolchain -CaseSensitive) { throw 'Baseline Rust toolchain differs' }
    $test = Read-Suites "${BaselinePrefix}_tests.log" $testExit
    $lints = Read-Lints "${BaselinePrefix}_clippy.jsonl" "${BaselinePrefix}_clippy_stderr.log" $lintExit
    [ordered]@{ commit = $Base; rustc = $toolchain; tests = $test; lints = $lints } |
        ConvertTo-Json -Depth 8 | Set-Content -Encoding utf8 -LiteralPath $Baseline
    "BASELINE_EVIDENCE tests=$($test.tests -join '/') lints=$([int](($lints.Values | Measure-Object -Sum).Sum))"
    return
}
if (-not (Test-Path -LiteralPath $Baseline)) { throw 'Capture the untouched workspace evidence first' }
$baselineEvidence = Get-Content -Raw -LiteralPath $Baseline | ConvertFrom-Json -AsHashtable
if ($baselineEvidence.commit -ne $Base -or (Compare-Object $toolchain @($baselineEvidence.rustc) -CaseSensitive)) {
    throw 'Baseline revision or Rust toolchain differs'
}

if ($Mode -eq 'capture') {
    $changed = @(Invoke-Checked git @('diff','--name-only',$Base))
    $changed += @(Invoke-Checked git @('ls-files','--others','--exclude-standard'))
    $wrong = @($changed | Where-Object { $_ -notin @($Harness, $Script, $Manifest, $Baseline, '.gitignore') })
    if ((Invoke-Checked git @('rev-parse','HEAD')) -ne $Base -or $wrong.Count -gt 0) {
        throw "Capture requires the recorded origin/main and the new judge only. Other changes: $wrong"
    }
    if (Test-Path -LiteralPath $Goldens) { throw "Golden directory already exists: $Goldens" }
    Invoke-Build
    $capture = @(Invoke-Checked $exe @('capture', $Goldens))
    $capture | Out-Host
    if (@($capture | Where-Object { $_ -like 'CAPTURE case=*' }).Count -ne $ExpectedRenders) { throw 'Incomplete capture' }
    if ('PIN affinity_mask=0x1 core=0' -notin $capture) { throw 'Core 0 was not confirmed' }
    $manifestLines = @(Read-Manifest)
    if ($manifestLines.Count -ne 2 * $ExpectedRenders) { throw 'Incomplete manifest' }
    $manifestLines | Set-Content -Encoding ascii -LiteralPath $Manifest
    return
}

$current = Invoke-Checked git @('rev-parse','HEAD')
$row = [ordered]@{
    utc = (Get-Date).ToUniversalTime().ToString('s') + 'Z'; base_sha = $current
    tier = $Tier; label = $Label; guard = 'FAIL'; verify = 'SKIP'
    worst_rms_abs_db = ''; worst_rms_rel_db = ''; worst_peak_db = ''; worst_peak_rel_db = ''
    f32_identical = ''; nonfinite = ''; new_subnormal = ''; allocs = ''; frees = ''; bytes = ''
    us512_44100 = ''; us512_48000 = ''; us512_96000 = ''; mean_us512 = ''; gain_pct = ''
    fmt = 'SKIP'; clippy = 'SKIP'; tests = 'SKIP'; decision = 'REVERT'
}
$errorText = ''
try {
    if (@(Invoke-Checked git @('diff','--cached','--name-only')).Count -ne 0) { throw 'Unstage working changes before judging' }
    $first = @(Invoke-Checked git @('rev-list','--first-parent','--reverse',"$Base..HEAD"))
    if ($first.Count -eq 0) { throw 'The judge is not frozen in Commit 1' }
    $c1 = $first[0]
    if ((Invoke-Checked git @('rev-parse',"$c1^")) -ne $Base) { throw 'Commit 1 does not descend directly from the captured base' }
    $firstPaths = @(Invoke-Checked git @('diff','--name-only',$Base,$c1))
    if (Compare-Object @($Harness,$Script,$Manifest,$Baseline,'.gitignore' | Sort-Object) @($firstPaths | Sort-Object)) { throw 'Commit 1 changes files outside the judge' }
    $existing = @(Invoke-Checked git @('ls-tree','--name-only','-r',$Base,'--',$Harness,$Script,$Manifest,$Baseline))
    if ($existing.Count -ne 0) { throw 'Commit 1 overwrites existing files' }
    $changed = @(Invoke-Checked git @('diff','--name-only',$c1))
    $untracked = @(Invoke-Checked git @('ls-files','--others','--exclude-standard'))
    $candidate = @(Invoke-Checked git @('diff','--name-only','HEAD'))
    # New files cannot replace the implementation selected by an existing manifest.
    if (@($untracked | Where-Object { $_ -ne $Results }).Count -ne 0) { throw "Untracked files: $untracked" }
    $wrong = @($changed | Where-Object {
        $path = $_
        $path -ne $Results -and ($path -notmatch '\.rs$' -or
            @($Source | Where-Object { $path -clike $_ }).Count -eq 0 -or
            $path -match '(^|/)(tests?|goldens?)(/|\.rs$)|_tests?\.rs$')
    })
    if ($wrong.Count -ne 0) { throw "Frozen files differ from Commit 1: $wrong" }
    if (@($candidate + $untracked | Where-Object { $_ -ne $Results }).Count -gt 0 -and $Results -in ($candidate + $untracked)) {
        throw 'Commit the previous judge ledger before changing DSP'
    }
    $want = @(Get-Content -LiteralPath $Manifest)
    $have = @(Read-Manifest)
    if ($want.Count -ne 2 * $ExpectedRenders -or (Compare-Object $want $have -CaseSensitive)) { throw 'Golden manifest mismatch' }
    $row.guard = 'GUARD_OK'
    'GUARD_OK'

    Invoke-Build
    $v = & $exe verify $Goldens
    $verifyExit = $LASTEXITCODE
    $v | Set-Content -LiteralPath (Join-Path $Goldens 'last_verify.log')
    $summary = @($v | Where-Object { $_ -like 'VERIFY_SUMMARY*' })
    if ($summary.Count -eq 1) {
        foreach ($key in 'worst_rms_abs_db','worst_rms_rel_db','worst_peak_db','worst_peak_rel_db','f32_identical','nonfinite','new_subnormal','allocs','frees','bytes') { $row[$key] = Read-Field $summary[0] $key }
        $summary | Out-Host
    }
    if ($verifyExit -ne 0 -or $summary.Count -ne 1 -or $summary[0] -notlike '* VERIFY_OK' -or
        'PIN affinity_mask=0x1 core=0' -notin $v -or @($v | Where-Object { $_ -like 'VERIFY case=*' }).Count -ne $ExpectedRenders) { throw 'Frozen null/real-time verification failed' }
    $row.verify = 'VERIFY_OK'
    $b = @(Invoke-Checked $exe @('bench'))
    $b | Set-Content -LiteralPath (Join-Path $Goldens 'last_bench.log')
    $bs = @($b | Where-Object { $_ -like 'BENCH_SUMMARY*' })
    if ($bs.Count -ne 1 -or 'PIN affinity_mask=0x1 core=0' -notin $b) { throw 'Core-0 benchmark did not complete' }
    foreach ($rate in '44100','48000','96000') { $row["us512_$rate"] = Read-Field $bs[0] "us_$rate" }
    $row.mean_us512 = Read-Field $bs[0] 'mean_us_per_512'
    $b | Where-Object { $_ -like 'BENCH_RATE*' -or $_ -like 'BENCH_SUMMARY*' } | Out-Host

    $fmtCode = Invoke-LoggedCargo 'last_fmt' @('fmt','--all','--','--check')
    $row.fmt = if ($fmtCode -eq 0) { 'ok' } else { "exit $fmtCode" }
    if ($fmtCode -ne 0) { throw 'Format gate failed' }
    if ($Tier -eq 'full') {
        $testsCode = Invoke-LoggedCargo 'last_tests' @('test','--locked','--workspace','--release','--no-fail-fast')
        $head = Read-Suites "$Goldens/last_tests.log" $testsCode
        $row.tests = "$($head.tests -join '/') pass/fail/ignored"
        $newFails = @($head.failures | Where-Object { $_ -notin $baselineEvidence.tests.failures })
        $missing = @($baselineEvidence.tests.suites.Keys | Where-Object {
            $key = $_
            $old = $baselineEvidence.tests.suites[$key]
            $new = $head.suites[$key]
            -not $new -or ($new[0] + $new[1]) -lt ($old[0] + $old[1])
        })
        & cargo clippy --locked --workspace --all-targets --message-format=json 1> "$Goldens/last_clippy.jsonl" 2> "$Goldens/last_clippy_stderr.log"
        $lints = Read-Lints "$Goldens/last_clippy.jsonl" "$Goldens/last_clippy_stderr.log" $LASTEXITCODE
        $newLints = @($lints.Keys | Where-Object { $lints[$_] -gt [int]$baselineEvidence.lints[$_] })
        $row.clippy = "$([int](($lints.Values | Measure-Object -Sum).Sum)) warnings, $($newLints.Count) new"
        if ($newFails.Count -or $newLints.Count -or $missing.Count) {
            throw "Workspace regressions: failures=$newFails missing tests=$missing clippy=$newLints"
        }
    }

    if ($c1 -eq $current -and $candidate.Count -eq 0) {
        $row.decision = 'BASELINE'
    } else {
        $published = @(Invoke-Checked git @('show', "HEAD:$Results"))
        $best = @($published | ConvertFrom-Csv -Delimiter "`t" | Where-Object decision -in 'BASELINE','KEEP') | Select-Object -Last 1
        if (-not $best) { throw 'No committed passing baseline' }
        $gain = 100.0 * (1.0 - [double]$row.mean_us512 / [double]$best.mean_us512)
        $row.gain_pct = '{0:F2}' -f $gain
        $row.decision = if ($candidate.Count -eq 0) { 'AUDIT' } elseif ($gain -ge 0.5) { 'KEEP' } else { 'REVERT(no gain)' }
    }
} catch {
    $errorText = $_.Exception.Message -replace "[`r`n`t]", ' '
    $row.label += " [$errorText]"
    "GATE_FAIL: $errorText"
}

if (-not (Test-Path -LiteralPath $Results)) { ($row.Keys -join "`t") | Set-Content -LiteralPath $Results }
(($row.Values | ForEach-Object { "$_" -replace "[`r`n`t]", ' ' }) -join "`t") | Add-Content -LiteralPath $Results
"DECISION=$($row.decision) mean_us512=$($row.mean_us512) guard=$($row.guard) verify=$($row.verify) fmt=$($row.fmt) clippy=$($row.clippy) tests=$($row.tests)"
if ($errorText) { exit 1 }
