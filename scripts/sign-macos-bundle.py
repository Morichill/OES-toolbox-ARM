"""Sign the Mach-O files and nested bundles in an existing macOS app."""

import argparse
import os
from pathlib import Path
import subprocess


MACHO_MAGIC = {
    bytes.fromhex(value)
    for value in ("feedface", "cefaedfe", "feedfacf", "cffaedfe",
                  "cafebabe", "bebafeca", "cafebabf", "bfbafeca")
}
BUNDLE_SUFFIXES = {".app", ".appex", ".bundle", ".framework", ".plugin", ".xpc"}


def sign_bundle(app, identity):
    signing = ["codesign", "--force", "--sign", identity,
               "--timestamp=none" if identity == "-" else "--timestamp"]
    paths = sorted(app.rglob("*"), key=lambda path: (-len(path.parts), str(path)))
    for path in paths:
        if path.is_symlink():
            continue
        if path.is_file():
            with path.open("rb") as handle:
                if handle.read(4) not in MACHO_MAGIC:
                    continue
            description = subprocess.check_output(["file", "-b", path], text=True)
            if "Mach-O" not in description:
                continue
            subprocess.run(["lipo", path, "-verify_arch", "arm64"], check=True)
            options = ["--options", "runtime"] if "executable" in description else []
            subprocess.run([*signing, *options, path], check=True)
        elif path.suffix in BUNDLE_SUFFIXES:
            options = [] if path.suffix == ".framework" else ["--options", "runtime"]
            subprocess.run([*signing, *options, path], check=True)
    subprocess.run([*signing, "--options", "runtime", app], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", "--verbose", app], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    sign_bundle(args.bundle, os.environ["OES_SIGNING_IDENTITY"])
