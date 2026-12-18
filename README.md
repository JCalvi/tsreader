# TsReader v1.40

Standalone builds of the MediaPortal DirectShow transport stream source filter for Windows. Choose **Win32** for a 32-bit player (including on 64-bit Windows) or **x64** for a 64-bit player. The filter is a COM component loaded by a DirectShow host. It does not include a player or decoders.

## Changes in v1.40

TsReader checks whether it needs more data every 10 ms during HEVC file playback. This gives high-bitrate recordings more time to fill the audio and video queues between frames. Existing queue limits still control whether a read occurs. Other codecs, live TV, timeshift buffers and RTSP retain their previous scheduling. Automatic speed adjustment and the late-frame cutoff are unchanged.

The initial v1.40 release uses Windows file and product version 1.40.0.0. Automated releases use 1.40.N.0, where N is the GitHub Actions build number. This is the standalone project's version. The upstream MediaPortal source baseline is 1.39.0.

## Get the filter

Download the combined Win32 and x64 ZIP from the [latest release](https://github.com/JCalvi/tsreader/releases/latest). Extract TsReader.ax to a permanent folder. The upstream projects use the dynamic Microsoft Visual C++ and MFC runtime, so the corresponding Visual C++ v14 Redistributable may be needed. MediaPortal itself is not required to build the filter.

Each job builds one architecture, registers the filter on a disposable Windows runner, creates its COM object and unregisters it before uploading. This checks loading and activation only. Playback, live timeshifting, seeking and channel changes require testing in the intended host.

## Automated releases

Every push or manual [Build TsReader](https://github.com/JCalvi/tsreader/actions/workflows/build.yml) run on `main` runs both Windows builds, COM checks and playback tests. Microsoft Defender scans the two filters and combined ZIP. Once all checks pass, GitHub publishes the verified ZIP and SHA-256 checksum as `v1.40.N`, tagged at the tested commit. Re-running an existing build keeps its number and leaves an existing release intact. Other branches cannot publish through this workflow.

## Playback test

The playback test runs automatically on main. For other branches, select **Run Wonderland on non-main branches** when starting a manual build. Each Windows runner downloads the Samsung demo (about 1 GB) and LAV Video 0.83, verifies their SHA-256 hashes and uses the matching build artifact. The test checks that the graph reaches the end of the clip and records decoded video and compressed audio timing in CSV files. Frame counts and gaps depend on runner performance. No screen or sound device is tested.

## Using an existing installation

The filter retains MediaPortal's CLSID `{B9559486-E1BB-45D3-A2A2-9A7AFE49B23F}`. Registering it replaces the filter path for that architecture. If your host can load the file directly, test that first. Otherwise close the host and record the previous path before changing registration.

On 64-bit Windows, use the appropriate command from an elevated command prompt, adjusting the path to your extracted copy.

```bat
REM 32-bit host
%SystemRoot%\SysWOW64\regsvr32.exe "C:\Filters\Win32\TsReader.ax"

REM 64-bit host
%SystemRoot%\System32\regsvr32.exe "C:\Filters\x64\TsReader.ax"
```

To roll back, use the same command with `/u` before the new file path, then register the previous copy using its original path. The automated smoke test is intended for a clean runner.

## Build from source

Use Windows, Visual Studio 2022 with Desktop development with C++, the Windows SDK and MFC for x86/x64, Git and Python 3.10+. From a Developer Command Prompt at the repository root, run either or both commands.

```bat
python build.py Win32
python build.py x64
```

To reproduce the version metadata for a release, add `--build-number N` to each command, replacing N with its build number. Without this option the source version is used.

Outputs are `dist/Win32/TsReader.ax` and `dist/x64/TsReader.ax`. Each invocation uses a separate temporary directory because the upstream projects share output paths between architectures.

The [original import](https://github.com/JCalvi/tsreader/commit/d289d6c9529299982cfad182c8cb60cf46f71f46) preserves the TsReader folder from [MediaPortal 1.39.0](https://github.com/MediaPortal/MediaPortal-1/tree/d1f11e283bd918521b1613b3488fe417fa2e5157/DirectShowFilters). The build fetches the pinned upstream BaseClasses, DvbCoreUtils, LiveMedia555 and supporting headers, then compiles the local TsReader sources. It skips the obsolete DirectX 9 NuGet package check in temporary project copies and uses the Windows SDK. Use the Git commit and artifact hash to identify a build.

See [LICENSE](LICENSE) and the individual upstream source notices.
