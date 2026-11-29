BeforeAll {
    $script:Script = Join-Path $PSScriptRoot '..' 'scripts' 'windows.ps1'

    function New-OrtLayout {
        param(
            [string]$ExtractRoot,
            [string]$ArchId = 'x64',
            [string]$Version = '1.20.1',
            [switch]$WithoutLibDirectory,
            [switch]$WithoutLibFiles,
            [switch]$WithoutDlls
        )

        $root = Join-Path $ExtractRoot "onnxruntime-win-$ArchId-$Version"
        New-Item -ItemType Directory -Path $root -Force | Out-Null
        if ($WithoutLibDirectory) { return $root }

        $lib = Join-Path $root 'lib'
        New-Item -ItemType Directory -Path $lib -Force | Out-Null
        if (-not $WithoutLibFiles) {
            Set-Content -LiteralPath (Join-Path $lib 'onnxruntime.lib') -Value 'lib'
        }
        if (-not $WithoutDlls) {
            Set-Content -LiteralPath (Join-Path $lib 'onnxruntime.dll') -Value 'dll'
        }
        return $root
    }

    # Writes a NuGet package fixture with distinct x64 and arm64 payloads and a manifest pinning it.
    function New-OrtPackage {
        param([string]$Directory, [string]$Version = '1.20.1', [switch]$Unpinned, [switch]$WithoutImportLibrary)

        $tree = Join-Path $Directory 'package-tree'
        foreach ($arch in @('x64', 'arm64')) {
            $native = Join-Path $tree "runtimes/win-$arch/native"
            New-Item -ItemType Directory -Path $native -Force | Out-Null
            Set-Content -LiteralPath (Join-Path $native 'onnxruntime.dll') -Value "$arch dll"
            if (-not $WithoutImportLibrary) {
                Set-Content -LiteralPath (Join-Path $native 'onnxruntime.lib') -Value "$arch lib"
            }
        }
        $include = Join-Path $tree 'build/native/include'
        New-Item -ItemType Directory -Path $include -Force | Out-Null
        Set-Content -LiteralPath (Join-Path $include 'onnxruntime_c_api.h') -Value 'header'
        $package = Join-Path $Directory 'fixture.nupkg'
        [System.IO.Compression.ZipFile]::CreateFromDirectory($tree, $package)
        $digest = (Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash.ToLowerInvariant()
        $manifest = Join-Path $Directory 'trusted.sha256'
        $lines = @('# fixture manifest')
        if (-not $Unpinned) { $lines += "$digest  microsoft.ml.onnxruntime.$Version.nupkg" }
        Set-Content -LiteralPath $manifest -Value $lines
        $env:ORT_CHECKSUMS_FILE = $manifest
        return $package
    }

    # ~keep CI runs all nine suites in a single pwsh process, so an environment variable left
    # ~keep behind here decides what the next file sees -- TEMP and USERPROFILE especially,
    # ~keep since [IO.Path]::GetTempPath() reads them. Snapshot on entry, hand back on exit.
    $script:SavedEnvironment = @{}
    foreach ($name in @('TEMP', 'GITHUB_WORKSPACE', 'GITHUB_ENV', 'RUNNER_ARCH', 'RUSTFLAGS', 'LIB', 'LIBRARY_PATH', 'ORT_CHECKSUMS_FILE', 'ORT_FIXTURE_PACKAGE')) {
        $script:SavedEnvironment[$name] = [Environment]::GetEnvironmentVariable($name)
    }
}

Describe 'setup-onnx-runtime windows.ps1' {
    BeforeEach {
        $script:Root = Join-Path ([System.IO.Path]::GetTempPath()) "onnx-$(New-Guid)"
        New-Item -ItemType Directory -Path $script:Root -Force | Out-Null
        $script:Workspace = Join-Path $script:Root 'workspace'
        New-Item -ItemType Directory -Path $script:Workspace -Force | Out-Null
        $script:GithubEnv = Join-Path $script:Root 'github-env'
        Set-Content -LiteralPath $script:GithubEnv -Value @()

        $env:TEMP = $script:Root
        $env:GITHUB_WORKSPACE = $script:Workspace
        $env:GITHUB_ENV = $script:GithubEnv
        $env:RUNNER_ARCH = 'X64'
        $env:RUSTFLAGS = $null
        $env:LIB = $null
        $env:LIBRARY_PATH = $null
        $env:ORT_CHECKSUMS_FILE = $null
        $script:ExtractRoot = Join-Path $env:TEMP 'onnxruntime'

        # ~keep The action runs this through `shell: pwsh`, where GitHub prepends
        # $ErrorActionPreference = 'stop'. The script sets no preference of its own, so the
        # ambient value decides whether its Write-Error calls are terminating. Reproducing the
        # runner's value here is what makes the error-path assertions faithful.
        $ErrorActionPreference = 'Stop'

        Mock Invoke-WebRequest { throw 'network disabled' }
    }

    AfterEach {
        Remove-Item -Recurse -Force $script:Root -ErrorAction SilentlyContinue
        $env:RUSTFLAGS = $null
        $env:LIB = $null
        $env:LIBRARY_PATH = $null
        $env:ORT_CHECKSUMS_FILE = $null
        $env:ORT_FIXTURE_PACKAGE = $null
    }

    It 'should_throw_usage_error_when_the_version_argument_is_missing' {
        $thrown = { & $script:Script } | Should -Throw -PassThru

        $thrown.Exception.Message | Should -BeExactly 'Usage: windows.ps1 <ortVersion> <destDir> [archId] [strategy]'
    }

    It 'should_throw_usage_error_when_the_destination_argument_is_missing' {
        $thrown = { & $script:Script '1.20.1' '' } | Should -Throw -PassThru

        $thrown.Exception.Message | Should -BeExactly 'Usage: windows.ps1 <ortVersion> <destDir> [archId] [strategy]'
    }

    It 'should_stage_the_pinned_x64_nuget_package_when_the_cache_is_cold' {
        $env:ORT_FIXTURE_PACKAGE = New-OrtPackage -Directory $script:Root
        Mock Invoke-WebRequest { Copy-Item -LiteralPath $env:ORT_FIXTURE_PACKAGE -Destination $OutFile }
        $ortRoot = Join-Path $script:ExtractRoot 'onnxruntime-win-x64-1.20.1'

        $output = @(& $script:Script '1.20.1' 'ort' 6>&1 | ForEach-Object { $_.ToString() })

        Should -Invoke Invoke-WebRequest -Times 1 -Exactly -ParameterFilter {
            $Uri -eq 'https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime/1.20.1/microsoft.ml.onnxruntime.1.20.1.nupkg' -and
            $ConnectionTimeoutSeconds -eq 30 -and $OperationTimeoutSeconds -eq 300
        }
        $output | Should -Contain 'microsoft.ml.onnxruntime.1.20.1.nupkg: SHA-256 verified'
        $output | Should -Contain 'Staged ONNX Runtime 1.20.1 (win-x64) from NuGet'
        (Get-Content -LiteralPath (Join-Path $ortRoot 'lib/onnxruntime.dll')) | Should -BeExactly 'x64 dll'
        (Get-Content -LiteralPath (Join-Path $ortRoot 'include/onnxruntime_c_api.h')) | Should -BeExactly 'header'
        (Get-Content -LiteralPath (Join-Path $script:Workspace 'ort/onnxruntime.lib')) | Should -BeExactly 'x64 lib'
        @(Get-ChildItem -Path $script:Root -Filter 'onnxruntime-nuget-*').Count | Should -Be 0
    }

    It 'should_stage_the_arm64_runtime_when_the_arch_id_argument_says_arm64' {
        $env:ORT_FIXTURE_PACKAGE = New-OrtPackage -Directory $script:Root
        Mock Invoke-WebRequest { Copy-Item -LiteralPath $env:ORT_FIXTURE_PACKAGE -Destination $OutFile }

        & $script:Script '1.20.1' 'ort' 'ARM64' | Out-Null

        (Get-Content -LiteralPath (Join-Path $script:ExtractRoot 'onnxruntime-win-arm64-1.20.1/lib/onnxruntime.dll')) |
            Should -BeExactly 'arm64 dll'
    }

    It 'should_fall_back_to_runner_arch_when_no_arch_id_argument_is_given' {
        $env:ORT_FIXTURE_PACKAGE = New-OrtPackage -Directory $script:Root
        Mock Invoke-WebRequest { Copy-Item -LiteralPath $env:ORT_FIXTURE_PACKAGE -Destination $OutFile }
        $env:RUNNER_ARCH = 'ARM64'

        & $script:Script '1.20.1' 'ort' | Out-Null

        (Get-Content -LiteralPath (Join-Path $script:Workspace 'ort/onnxruntime.dll')) | Should -BeExactly 'arm64 dll'
    }

    It 'should_treat_any_non_arm64_architecture_as_x64' {
        $env:ORT_FIXTURE_PACKAGE = New-OrtPackage -Directory $script:Root
        Mock Invoke-WebRequest { Copy-Item -LiteralPath $env:ORT_FIXTURE_PACKAGE -Destination $OutFile }

        & $script:Script '1.20.1' 'ort' 'ppc64le' | Out-Null

        (Get-Content -LiteralPath (Join-Path $script:ExtractRoot 'onnxruntime-win-x64-1.20.1/lib/onnxruntime.dll')) |
            Should -BeExactly 'x64 dll'
    }

    It 'should_refuse_a_tampered_nuget_package_without_staging' {
        New-OrtPackage -Directory $script:Root | Out-Null
        Mock Invoke-WebRequest { Set-Content -LiteralPath $OutFile -Value 'tampered' }

        $thrown = { & $script:Script '1.20.1' 'ort' } | Should -Throw -PassThru

        $thrown.Exception.Message | Should -BeLike 'SHA-256 mismatch for microsoft.ml.onnxruntime.1.20.1.nupkg: expected *'
        Test-Path (Join-Path $script:ExtractRoot 'onnxruntime-win-x64-1.20.1') | Should -BeFalse
        Test-Path (Join-Path $script:Workspace 'ort') | Should -BeFalse
    }

    It 'should_fail_without_caching_a_partial_tree_when_the_package_lacks_the_import_library' {
        $env:ORT_FIXTURE_PACKAGE = New-OrtPackage -Directory $script:Root -WithoutImportLibrary
        Mock Invoke-WebRequest { Copy-Item -LiteralPath $env:ORT_FIXTURE_PACKAGE -Destination $OutFile }

        $thrown = { & $script:Script '1.20.1' 'ort' 'ARM64' } | Should -Throw -PassThru

        $thrown.Exception.Message | Should -BeExactly 'microsoft.ml.onnxruntime.1.20.1.nupkg has no runtimes/win-arm64/native/onnxruntime.lib'
        Test-Path (Join-Path $script:ExtractRoot 'onnxruntime-win-arm64-1.20.1') | Should -BeFalse
        Test-Path (Join-Path $script:Workspace 'ort') | Should -BeFalse
        @(Get-ChildItem -Path $script:Root -Filter 'onnxruntime-nuget-*').Count | Should -Be 0
    }

    It 'should_fail_without_a_fallback_when_the_nuget_download_fails' {
        New-OrtPackage -Directory $script:Root | Out-Null

        $thrown = { & $script:Script '1.20.1' 'ort' } | Should -Throw -PassThru

        $thrown.Exception.Message | Should -BeExactly 'NuGet download of microsoft.ml.onnxruntime.1.20.1.nupkg failed and the PyPI wheel has no import library to link against: network disabled'
        Should -Invoke Invoke-WebRequest -Times 1 -Exactly
    }

    It 'should_refuse_an_unpinned_version_before_any_download' {
        New-OrtPackage -Directory $script:Root -Unpinned | Out-Null

        $thrown = { & $script:Script '1.20.1' 'ort' } | Should -Throw -PassThru

        $thrown.Exception.Message | Should -BeExactly 'Expected exactly one pinned SHA-256 for microsoft.ml.onnxruntime.1.20.1.nupkg'
        Should -Invoke Invoke-WebRequest -Times 0 -Exactly
    }

    It 'should_pin_the_default_version_in_the_committed_manifest' {
        $thrown = { & $script:Script '9.9.9' 'ort' } | Should -Throw -PassThru
        $thrown.Exception.Message | Should -BeExactly 'Expected exactly one pinned SHA-256 for microsoft.ml.onnxruntime.9.9.9.nupkg'

        Mock Invoke-WebRequest { throw 'stop after the pin lookup' }
        $thrown = { & $script:Script '1.32.0' 'ort' } | Should -Throw -PassThru
        $thrown.Exception.Message | Should -BeLike 'NuGet download of microsoft.ml.onnxruntime.1.32.0.nupkg failed*'
    }

    It 'should_reject_an_invalid_version_before_any_download' {
        $thrown = { & $script:Script '../1.20.1' 'ort' } | Should -Throw -PassThru

        $thrown.Exception.Message | Should -BeExactly 'Invalid ONNX Runtime version: ../1.20.1'
        Should -Invoke Invoke-WebRequest -Times 0 -Exactly
    }

    It 'should_skip_the_download_when_the_extracted_runtime_is_already_cached' {
        New-OrtLayout -ExtractRoot $script:ExtractRoot | Out-Null

        $output = @(& $script:Script '1.20.1' 'ort' 6>&1 | ForEach-Object { $_.ToString() })

        $output | Should -Contain 'Cache hit: Using cached ONNX Runtime 1.20.1'
        Should -Invoke Invoke-WebRequest -Times 0 -Exactly
    }

    It 'should_fail_when_the_extracted_runtime_has_no_lib_directory' {
        New-OrtLayout -ExtractRoot $script:ExtractRoot -WithoutLibDirectory | Out-Null
        $expectedLib = Join-Path (Join-Path $script:ExtractRoot 'onnxruntime-win-x64-1.20.1') 'lib'

        $thrown = { & $script:Script '1.20.1' 'ort' } | Should -Throw -PassThru

        $thrown.Exception.Message | Should -BeExactly "ERROR: ONNX Runtime lib directory missing at $expectedLib"
    }

    It 'should_fail_when_the_lib_directory_contains_no_library_files' {
        New-OrtLayout -ExtractRoot $script:ExtractRoot -WithoutLibFiles | Out-Null
        $expectedLib = Join-Path (Join-Path $script:ExtractRoot 'onnxruntime-win-x64-1.20.1') 'lib'

        $thrown = { & $script:Script '1.20.1' 'ort' } | Should -Throw -PassThru

        $thrown.Exception.Message | Should -BeExactly "ERROR: No ONNX Runtime library files found in $expectedLib"
    }

    It 'should_fail_when_no_runtime_dlls_are_found_anywhere_under_the_runtime_root' {
        $root = New-OrtLayout -ExtractRoot $script:ExtractRoot -WithoutDlls

        $thrown = { & $script:Script '1.20.1' 'ort' } | Should -Throw -PassThru

        $thrown.Exception.Message | Should -BeExactly "ERROR: No ONNX Runtime runtime DLLs found under $root"
    }

    It 'should_copy_the_libraries_and_dlls_into_a_relative_destination_under_the_workspace' {
        New-OrtLayout -ExtractRoot $script:ExtractRoot | Out-Null

        & $script:Script '1.20.1' 'ort-dest' | Out-Null

        $dest = Join-Path $script:Workspace 'ort-dest'
        (Get-ChildItem -Path $dest | Select-Object -ExpandProperty Name | Sort-Object) |
            Should -BeExactly @('onnxruntime.dll', 'onnxruntime.lib')
    }

    It 'should_copy_into_an_absolute_destination_without_prefixing_the_workspace' {
        New-OrtLayout -ExtractRoot $script:ExtractRoot | Out-Null
        $dest = Join-Path $script:Root 'absolute-dest'

        & $script:Script '1.20.1' $dest | Out-Null

        (Get-ChildItem -Path $dest | Select-Object -ExpandProperty Name | Sort-Object) |
            Should -BeExactly @('onnxruntime.dll', 'onnxruntime.lib')
    }

    It 'should_write_the_system_strategy_environment_by_default' {
        New-OrtLayout -ExtractRoot $script:ExtractRoot | Out-Null
        $ortLib = Join-Path (Join-Path $script:ExtractRoot 'onnxruntime-win-x64-1.20.1') 'lib'
        $dest = Join-Path $script:Workspace 'ort'

        & $script:Script '1.20.1' 'ort' | Out-Null

        $written = Get-Content -LiteralPath $script:GithubEnv
        $written | Should -Contain "ORT_LIB_LOCATION=$ortLib"
        $written | Should -Contain 'ORT_PREFER_DYNAMIC_LINK=1'
        $written | Should -Contain 'ORT_SKIP_DOWNLOAD=1'
        $written | Should -Contain 'ORT_STRATEGY=system'
        $written | Should -Contain "ORT_DYLIB_PATH=$dest\onnxruntime.dll"
        $written | Should -Contain "RUSTFLAGS=-L $ortLib"
    }

    It 'should_omit_the_system_only_variables_for_the_bundled_strategy' {
        New-OrtLayout -ExtractRoot $script:ExtractRoot | Out-Null
        $ortLib = Join-Path (Join-Path $script:ExtractRoot 'onnxruntime-win-x64-1.20.1') 'lib'

        $output = @(& $script:Script '1.20.1' 'ort' '' 'bundled' 6>&1 | ForEach-Object { $_.ToString() })

        $output | Should -Contain 'Using bundled ORT strategy (Windows) - dynamic linking against pre-downloaded ORT (no static binaries for windows-gnu)'
        $written = Get-Content -LiteralPath $script:GithubEnv
        $written | Should -Contain "ORT_LIB_LOCATION=$ortLib"
        $written | Should -Not -Contain 'ORT_SKIP_DOWNLOAD=1'
        $written | Should -Not -Contain 'ORT_STRATEGY=system'
    }

    It 'should_append_the_library_directory_to_existing_rustflags' {
        New-OrtLayout -ExtractRoot $script:ExtractRoot | Out-Null
        $env:RUSTFLAGS = '-C target-cpu=native'
        $ortLib = Join-Path (Join-Path $script:ExtractRoot 'onnxruntime-win-x64-1.20.1') 'lib'

        & $script:Script '1.20.1' 'ort' | Out-Null

        Get-Content -LiteralPath $script:GithubEnv | Should -Contain "RUSTFLAGS=-C target-cpu=native -L $ortLib"
    }

    AfterAll {
        foreach ($entry in $script:SavedEnvironment.GetEnumerator()) {
            [Environment]::SetEnvironmentVariable($entry.Key, $entry.Value)
        }
    }
}
