![screenshot](https://github.com/Julian-Held/OES-toolbox/assets/3911345/9eaa9d33-d2ff-423d-a721-5da42fed85d7)

# OES toolbox
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.13986864.svg)](https://doi.org/10.5281/zenodo.13986864)



Helping out with optical emission spectroscopy of low-temperature plasmas.

- Identifying optical emission lines.
- Fitting molecular spectra.
- Batch processing.
- Free and open-source.
### [**Download**](https://github.com/Julian-Held/OES-toolbox/releases/latest)

## Windows 11 ARM64

Download `OES-Toolbox-Windows-ARM64-Setup.exe` from the
[GitHub release](https://github.com/Morichill/OES-toolbox-ARM/releases/latest).
The installer adds OES Toolbox to the Start menu and to **Settings → Apps →
Installed apps**. It installs for the current user without administrator access.

## Desktop builds

| System | Installation |
| --- | --- |
| Windows 11 ARM64 or x64 | Run the matching `OES-Toolbox-Windows-…-Setup.exe` from [Windows build artifacts](https://github.com/Morichill/OES-toolbox-ARM/actions/workflows/windows-arm64.yml). |
| macOS on Apple Silicon or Intel | Open the matching `.dmg` from [macOS and Linux build artifacts](https://github.com/Morichill/OES-toolbox-ARM/actions/workflows/unix-packages.yml) and drag OES Toolbox to Applications. CI images are ad-hoc signed. Trusted distribution outside the App Store requires Developer ID signing and notarization. |
| Ubuntu 24.04 or another compatible Debian-based distribution with glibc 2.39+ | Install the matching `amd64` or `arm64` `.deb` from [GitHub Releases](https://github.com/Morichill/OES-toolbox-ARM/releases) with `sudo apt install ./oes-toolbox_1.5.1_amd64.deb` (substitute the actual filename). |
| Other supported desktop Linux distributions | Install this checkout with `pipx install .` using a supported native Python and the system Qt runtime libraries. Launch `OES-toolbox` from the terminal. |

The built packages bundle Python and application dependencies. Linux also uses
shared libraries provided by the system package manager.

Here `x64`, `x86_64`, and `amd64` refer to 64-bit Intel/AMD systems, while
`ARM64`, `aarch64`, and Apple Silicon refer to 64-bit Arm. 32-bit x86 and Arm
are outside the supported platform matrix for the current Qt 6 and scientific
dependencies. [Qt supported platforms](https://doc.qt.io/qt-6/supported-platforms.html)

GitHub Actions can assemble the Apple Silicon DMG on an Intel Mac with native
ARM64 dependencies and verify the Mach-O architectures and disk image. Request
the native Apple Silicon runner in the workflow to run the GUI smoke test on Arm.

The application starts in the system language when supported. Use **View → Language**
to choose English, Russian, German, French, Japanese, Simplified Chinese or Traditional
Chinese. Restart OES Toolbox to apply the change.

Use **Tools → Find spectral peaks…** to measure peaks in the displayed spectra.
The table reports wavelength, intensity, prominence and width at half prominence.
The minimum prominence is relative to each spectrum’s intensity range. Peak
measurements can be exported as CSV.

**Tools → Fit an emission line…** fits a Gaussian or Lorentzian profile and a
linear baseline to an isolated feature. Compare the measured points with the
model and residuals. Export the center, FWHM, height, area within the chosen
wavelength interval and fit diagnostics to CSV.

**Tools → Integrate spectral bands…** reports signed areas on the measured
wavelength grid with baseline subtraction using band edges or two continuum
windows. Enable band B to compare two bands using A/B. The results and analysis
settings can be saved as CSV.

**Tools → Batch integrate spectral bands…** applies one set of band and baseline
settings to the files in a folder and exports a single CSV with one row per scan.
Unreadable files and incomplete measurements are identified in the CSV.

### Windows portable build

Download the archive for your architecture from a successful run of the
[Windows workflow](https://github.com/Morichill/OES-toolbox-ARM/actions/workflows/windows-arm64.yml).
Extract the ZIP and open `OES-toolbox.cmd` in the extracted
folder. Keep the `runtime` folder beside it. The portable build includes native
Python, Qt, and the scientific libraries.

To build locally, use PowerShell 7.4 or newer with native CPython 3.13. On ARM64,
also install the Visual Studio ARM64 C++ tools and Windows SDK to build PyERFA.

```powershell
./scripts/build-windows-arm64.ps1 -Architecture ARM64
./scripts/build-windows-installer.ps1 -Architecture ARM64
```

The ZIP is written to `dist/`. Windows ARM64 uses Fastparquet for `.par` files
and pandas' C parser for delimited text. Existing OES toolbox `.par` saves can
be opened on Windows ARM64.

Use `-Architecture x64` for both commands on a Windows x64 build host. The second
command packages the ZIP with Inno Setup and writes the EXE and SHA-256 to `dist/`.

For a signed Windows release, use a publicly trusted code-signing certificate
with an accessible private key in the signing user's Windows certificate store,
and the Windows SDK's SignTool. Run the signing step on the finished installer.

```powershell
./scripts/sign-windows-installer.ps1 -Installer dist/OES-Toolbox-Windows-ARM64-Setup.exe -Thumbprint YOUR_CERTIFICATE_THUMBPRINT
```

The signing step requires a valid timestamp, verifies the signature and regenerates
the checksum. A trusted signature identifies the publisher. SmartScreen reputation
can still take time to build. [Microsoft signing guidance](https://learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options)

Powered by [owl](https://github.com/Julian-Held/owl), [Moose](https://github.com/AntoineTUE/Moose)/[MassiveOES](https://bitbucket.org/OES_muni/massiveoes), [astroquery](https://github.com/astropy/astroquery) and others.   


## Documentation

Open **Help → User guide** or press **F1** for the offline guide. It covers
installation, import and calibration, atomic and molecular identification,
peaks and band integration, continuum fitting, export, and troubleshooting.
Windows Setup also creates a Start menu shortcut to the guide.

[English](OES_toolbox/help/en.md) · [Русский](OES_toolbox/help/ru.md) ·
[Deutsch](OES_toolbox/help/de.md) · [Français](OES_toolbox/help/fr.md) ·
[日本語](OES_toolbox/help/ja.md) · [简体中文](OES_toolbox/help/zh_CN.md) ·
[繁體中文](OES_toolbox/help/zh_TW.md)

* [Installation](https://github.com/Julian-Held/OES-toolbox/wiki/Installation)
* [How to cite](https://github.com/Julian-Held/OES-toolbox/wiki/How-to-cite)
* [Usage](https://github.com/Julian-Held/OES-toolbox/wiki/Usage)

## Supported file types
The software currently supports the following file types:
- Avantes .txt: Supports optional background subtraction and multiple measurements.
- Andor .asc
- Ocean Optics txt
- Other Text/ascii/csv: Automatic determination of headers, delimiters and decimal symbol. Please open an issue with an example if your text file fails to load.
- Avantes .RAW8 (but not .RWD8 or .STR8)
- Andor .sif
- Princeton Instruments .SPE

If you would like support for further file types, please create an issue and provide an example file. The chance of getting support into the software is much higher if you can also provide an example python script on how to load the file (or point me to a python library which can read the file).

## Citation
Julian Held (2024) OES-toolbox: v0.4.0 https://doi.org/10.5281/zenodo.13986864

> [!NOTE]
> Please make sure to cite all appropriate sources when publishing results obtained using the software.
>
> [The wiki has more information.](https://github.com/Julian-Held/OES-toolbox/wiki/How-to-cite)
