"""Build a self-contained macOS DMG or Linux DEB using uv's managed Python."""

import argparse
import hashlib
import os
import plistlib
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.request import urlretrieve
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
DIST = REPO / "dist"
APP_NAME = "OES Toolbox"
INSTALL_DIR = Path("/opt/oes-toolbox")
MAC_ARM_PYTHON = "cpython-3.13.12+20260303-aarch64-apple-darwin-install_only.tar.gz"
MAC_ARM_PYTHON_SHA256 = "267592285674e21982d84f2cd0b56e13e63ce60c3e85ffb0d67a842edaf5b5e9"


def build_project_wheel(directory, version):
    build_env = {**os.environ, "SETUPTOOLS_SCM_PRETEND_VERSION": version}
    subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", directory, REPO],
                   env=build_env, check=True)
    return directory / f"oes_toolbox-{version}-py3-none-any.whl"


def prepare_runtime(destination, version):
    runtime = destination / "runtime"
    shutil.copytree(sys.base_prefix, runtime, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
    interpreter = runtime / "bin/python3"
    packages = runtime / f"lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages"
    with tempfile.TemporaryDirectory(prefix="oes-wheel-") as temp:
        wheel = build_project_wheel(Path(temp), version)
        subprocess.run([sys.executable, "-m", "pip", "install", "--only-binary=:all:", "--no-binary=sif-parser",
                        "--target", packages, wheel], check=True)
    shutil.copyfile(REPO / "LICENSE", destination / "LICENSE")
    subprocess.run([interpreter, "-I", REPO / "tests/smoke_desktop.py", platform.machine(), version], check=True)


def prepare_macos_arm_runtime(destination, version):
    """Assemble an ARM64 app on an Intel Mac using ARM64 runtime and wheels."""
    with tempfile.TemporaryDirectory(prefix="oes-arm64-runtime-") as temp:
        scratch = Path(temp)
        archive = scratch / MAC_ARM_PYTHON
        release = "https://github.com/astral-sh/python-build-standalone/releases/download/20260303"
        urlretrieve(f"{release}/{MAC_ARM_PYTHON}", archive)
        with archive.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != MAC_ARM_PYTHON_SHA256:
                raise ValueError("Apple Silicon Python archive checksum mismatch")
        with tarfile.open(archive, "r:gz") as handle:
            handle.extractall(destination, filter="data")
        runtime = destination / "runtime"
        (destination / "python").rename(runtime)

        wheels = scratch / "wheels"
        build_project_wheel(wheels, version)
        subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", wheels,
                        "sif-parser>=0.3.5"], check=True)
        pure_wheels = sorted(wheels.glob("*-none-any.whl"))
        if len(pure_wheels) != 2 or len(list(wheels.glob("*.whl"))) != 2:
            raise RuntimeError("Both locally built wheels must be architecture-independent")
        packages = runtime / "lib/python3.13/site-packages"
        subprocess.run(["uv", "pip", "install", "--python", sys.executable, "--python-version", "3.13.12",
                        "--python-platform", "aarch64-apple-darwin", "--only-binary=:all:", "--target", packages,
                        *pure_wheels], check=True)
    shutil.copyfile(REPO / "LICENSE", destination / "LICENSE")
    binaries = [runtime / "bin/python3.13", *runtime.rglob("*.so"), *runtime.rglob("*.dylib")]
    if not any(path.name.startswith("QtCore.") for path in binaries):
        raise RuntimeError("Apple Silicon runtime does not include PyQt6")
    for binary in binaries:
        subprocess.run(["lipo", binary, "-verify_arch", "arm64"], check=True)
    help_files = {file.stem for file in (packages / "OES_toolbox/help").glob("*.md")}
    if help_files != {"en", "ru", "de", "fr", "ja", "zh_CN", "zh_TW"}:
        raise RuntimeError("The Apple Silicon runtime is missing bundled help translations")
    if not (packages / f"oes_toolbox-{version}.dist-info/METADATA").is_file():
        raise RuntimeError(f"The Apple Silicon runtime does not include OES Toolbox {version}")


def create_launcher(path, runtime_dir):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'''#!/bin/sh
exec "{runtime_dir}/bin/python3" -I -m OES_toolbox "$@"
''', encoding="utf-8")
    path.chmod(0o755)


def make_dmg(stage, version, arch):
    contents = stage / f"{APP_NAME}.app" / "Contents"
    resources = contents / "Resources"
    resources.mkdir(parents=True)
    launcher = contents / "MacOS" / "oes-toolbox"
    create_launcher(launcher, '$(cd "$(dirname "$0")/../Resources" && pwd)/runtime')
    iconset = stage / "OES.iconset"
    iconset.mkdir()
    for size in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            resolution = str(size * scale)
            suffix = "@2x" if scale == 2 else ""
            subprocess.run(["sips", "-z", resolution, resolution, REPO / "icon.png", "--out",
                            iconset / f"icon_{size}x{size}{suffix}.png"], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["iconutil", "-c", "icns", iconset, "-o", resources / "OES.icns"], check=True)
    shutil.rmtree(iconset)
    with (contents / "Info.plist").open("wb") as handle:
        plistlib.dump({
            "CFBundleName": APP_NAME, "CFBundleDisplayName": APP_NAME, "CFBundlePackageType": "APPL",
            "CFBundleIdentifier": "com.oes-toolbox.desktop", "CFBundleExecutable": launcher.name,
            "CFBundleShortVersionString": version, "CFBundleVersion": version, "CFBundleIconFile": "OES.icns",
            "NSHighResolutionCapable": True, "CFBundleLocalizations": ["en", "ru", "de", "fr", "ja", "zh-Hans", "zh-Hant"],
        }, handle)
    if arch == platform.machine():
        prepare_runtime(resources, version)
    else:
        prepare_macos_arm_runtime(resources, version)
    app = contents.parent
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", app], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", app], check=True)
    (stage / "Applications").symlink_to("/Applications")
    output = DIST / f"OES-Toolbox-macOS-{arch}.dmg"
    subprocess.run(["hdiutil", "create", "-ov", "-format", "UDZO", "-volname", APP_NAME,
                    "-srcfolder", stage, output], check=True)
    subprocess.run(["hdiutil", "verify", output], check=True)


def make_deb(stage, version):
    arch = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]
    app = stage / INSTALL_DIR.relative_to("/")
    app.mkdir(parents=True)
    prepare_runtime(app, version)
    create_launcher(stage / "usr/bin/oes-toolbox", INSTALL_DIR / "runtime")
    applications = stage / "usr/share/applications"
    applications.mkdir(parents=True)
    (applications / "oes-toolbox.desktop").write_text("""[Desktop Entry]
Type=Application
Name=OES Toolbox
Comment=Optical emission spectroscopy of low-temperature plasmas
Exec=oes-toolbox
Icon=oes-toolbox
Terminal=false
Categories=Science;Education;
""", encoding="utf-8")
    icon = stage / "usr/share/pixmaps/oes-toolbox.png"
    icon.parent.mkdir(parents=True)
    shutil.copyfile(REPO / "icon.png", icon)
    control = stage / "DEBIAN"
    control.mkdir()
    qt_dependencies = (
        "libgl1", "libegl1", "libdbus-1-3", "libfontconfig1", "libfreetype6", "libglib2.0-0t64",
        "libice6", "libsm6", "libx11-6", "libx11-xcb1", "libxkbcommon0", "libxkbcommon-x11-0",
        "libxcb1", "libxcb-cursor0", "libxcb-icccm4", "libxcb-image0", "libxcb-keysyms1",
        "libxcb-randr0", "libxcb-render0", "libxcb-render-util0", "libxcb-shape0", "libxcb-shm0",
        "libxcb-sync1", "libxcb-xfixes0", "libxcb-xkb1", "libwayland-client0", "libwayland-cursor0",
        "libwayland-egl1", "libstdc++6", "zlib1g",
    )
    (control / "control").write_text(f"""Package: oes-toolbox
Version: {version}
Architecture: {arch}
Maintainer: OES Toolbox contributors <noreply@github.com>
Homepage: https://github.com/Morichill/OES-toolbox-ARM
Section: science
Priority: optional
Depends: libc6 (>= 2.39), {", ".join(qt_dependencies)}
Recommends: fonts-noto-cjk
Description: Optical emission spectroscopy of low-temperature plasmas
 OES Toolbox identifies emission lines and fits molecular and continuum spectra.
""", encoding="utf-8")
    subprocess.run(["dpkg-deb", "--root-owner-group", "--build", stage,
                    DIST / f"oes-toolbox_{version}_{arch}.deb"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default="1.2.0")
    parser.add_argument("--mac-arch", choices=("arm64", "x86_64"))
    args = parser.parse_args()
    if sys.prefix == sys.base_prefix:
        parser.error("Run from a virtual environment based on uv-managed Python.")
    system = platform.system()
    machine = platform.machine()
    if args.mac_arch is not None and not (system == "Darwin" and
            (args.mac_arch == machine or (machine == "x86_64" and args.mac_arch == "arm64"))):
        parser.error("An ARM64 Mac package can be built on Intel Mac; other cross builds are unsupported.")
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="oes-toolbox-") as stage:
        root = Path(stage)
        root.chmod(0o755)
        if system == "Darwin":
            make_dmg(root, args.version, args.mac_arch or machine)
        elif system == "Linux":
            make_deb(root, args.version)
        else:
            parser.error("Use the Windows PowerShell build scripts on Windows.")


if __name__ == "__main__":
    main()
