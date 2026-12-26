# OES Toolbox

## Installation and language

- **Windows 11:** choose the **x64** setup for 64-bit Intel or AMD PCs, or **ARM64** for Windows on Arm. Setup works offline, installs for the current user, and creates Start menu shortcuts. Remove it under **Settings → Apps → Installed apps**.
- **macOS:** choose Intel or Apple Silicon, open the DMG, and drag OES Toolbox to Applications. Use a notarized build for trusted distribution.
- **Linux:** choose `amd64` or `arm64` on a compatible Debian-based system such as Ubuntu 24.04. Install the downloaded file with `sudo apt install ./<filename>.deb`. Remove it with `sudo apt remove oes-toolbox`.
- **32-bit x86 and ARM:** the current Qt 6 and scientific stack do not provide supported native packages.

Use **View → Language**, select a language, and restart. Reopen this guide with **Help → User guide** or **F1**.

## Open and plot spectra

Use **File → Open Files**, open a folder, or drag input onto the file tree. Select a spectrum or expand a file to choose a scan or region of interest (ROI). Switch between plotting selected and checked items in the left pane. Zoom to individual features, then use the plot’s context menu to restore the full view.

Supported inputs include Andor SIF/ASC, Avantes RAW8 and text, Princeton Instruments SPE, Horiba exports, compatible NetCDF datasets, and delimited text. For generic text, provide a wavelength column in nm followed by intensity columns and keep delimiters and decimal marks consistent.

## Background and calibration

Use a dark or reference spectrum recorded with matching acquisition settings and wavelength sampling. Use **Use as background** in the file tree, or choose a separate background file. Inspect the result with **Subtract background** enabled. Saturated samples and mismatched dark spectra can distort peak shapes and line areas.

Under **Settings → Intensity Calibration**, add a two-column wavelength/sensitivity file. Wavelength must be in nm and the relative sensitivity must match the spectrometer configuration. Use a decimal point and tab or comma delimiter. Compare spectra at different wavelengths only after accounting for the instrument response. Relative correction alone does not give absolute radiance.

## Atomic lines and NIST

In **Identification**, enter species such as `H I, Ar I-III` and select **Display**. Roman numerals identify ionization stages. An internet connection is needed for NIST queries. Compare the observed positions with several expected lines of the same species and consider blends, calibration error, and air versus vacuum wavelengths. NIST relative intensities depend on the source. Use the LTE overlay as a model at the chosen electron temperature, not as a temperature measurement.

[NIST Atomic Spectra Database line help](https://physics.nist.gov/PhysRefData/ASD/Html/lineshelp.html)

## Peaks, band areas and ratios

**Tools → Find spectral peaks…** reports local maxima from the displayed measurements. Prominence is measured above the local surroundings, and the threshold is a percentage of the total intensity range of each spectrum. The reported width is measured at half prominence and includes instrumental broadening.

**Tools → Fit an emission line…** fits a Gaussian or Lorentzian profile together with a straight baseline. Zoom in on one isolated line, choose the measured spectrum, and check the wavelength bounds. Include baseline on both sides and use a line with at least three samples within its half-maximum width. Compare the fit with the measured points and check the residuals before interpreting the result. The CSV includes the center, height above baseline, FWHM, fitted area within the chosen interval, baseline parameters, and RMSE. The measured width includes instrumental broadening.

**Tools → Integrate spectral bands…** integrates the intensity over band A in nm. Enable band B to calculate A/B on the same spectrum. Use non-overlapping windows and allow space on both sides of each feature. By default, a line between the two edge intensities is subtracted before integration. Areas are signed, in intensity units × nm. A blank indicates incomplete data, or for A/B, a missing or non-positive area B. Save the table as CSV.

If band edges still contain emission, select **Straight line from continuum windows**. Set the width of each window and the gap from the nearest band edge in nm. The software averages the intensity over each window and connects those averages at the window midpoints. Choose line-free windows on both sides. The settings apply separately around A and B and are included in the CSV. A missing or incomplete window leaves the corresponding area blank.

Example: plot an argon spectrum, bracket two isolated lines in A and B, and repeat the same windows and baseline settings for each acquisition. Compare ratios only when the response correction and acquisition conditions are comparable. A ratio alone does not determine temperature or density without a validated model.

**Tools → Batch integrate spectral bands…** applies the same band and baseline settings to the files directly in a selected folder. It analyzes the data as loaded from each file, without the main graph’s corrections. Export one CSV with a row for each scan and its file and dataset identifiers. `incomplete` means an area could not be calculated, and `unreadable` marks a file with no readable spectra. If area B is zero or negative, A/B is empty.

## Molecular bands and continuum

Use **Molecules** to overlay candidate bands or fit compatible models. Restrict the wavelength range, set an instrument profile, and choose rotational and vibrational temperature starting values. Inspect peak positions, envelopes, and residual differences before interpreting fitted temperatures. Blends and an incorrect instrument profile can bias the fit.

Use **Continuum** for a blackbody-shaped fit. Choose a continuum-dominated region, avoid line-rich or saturated regions, and check the effect of minimum/median filters and the vertical offset. The fitted continuum temperature is a model parameter. It need not agree with electron or molecular temperatures.

## Export, reproduce and troubleshoot

Use **File → Save data** for plotted spectra you want to open again. Use **File → Export** for data, identification tables, and fit results. Use the graph or its context menu for image and vector export. Keep the original data and record background, response curve, wavelength windows, model settings and package version alongside the output.

If no spectrum appears, check the selection mode and expand the file tree. If a band is blank, check the wavelength coverage and missing samples. If a NIST query fails, verify the species format and connection. Report persistent problems with the package version, architecture, steps and a shareable sample file.

[Project issues](https://github.com/Morichill/OES-toolbox-ARM/issues)
