#!/bin/bash
set -euo pipefail

mode=${1:?expected preflight or release}
[[ "$mode" = preflight || "$mode" = release ]]
test "$(uname -m)" = arm64
sw_vers
sysctl -n machdep.cpu.brand_string

repo=$(cd "$(dirname "$0")/.." && pwd)
scratch=$(mktemp -d)
mount="$scratch/mount"
stage="$scratch/stage"
app="$stage/OES Toolbox.app"
installed="$scratch/Applications/OES Toolbox.app"
log="$scratch/launch.log"
mounted=0
app_pid=
cleanup() {
  if [[ -n "$app_pid" ]]; then kill "$app_pid" 2>/dev/null || true; fi
  if [[ "$mounted" = 1 ]]; then hdiutil detach "$mount" || true; fi
  if [[ -f "$log" ]]; then cat "$log"; fi
  rm -f "$scratch/signing.p12" "$scratch/notary.p8"
}
trap cleanup EXIT
mkdir -p "$stage" "$mount" "$(dirname "$installed")"

original=OES-Toolbox-macOS-arm64.dmg
url=https://github.com/Morichill/OES-toolbox-ARM/releases/download/v1.2.0
curl --fail --show-error --silent --location --retry 4 -o "$scratch/$original" "$url/$original"
(
  cd "$scratch"
  printf '%s  %s\n' b94bc539afd60a3d9f7aeb958c3a50fdd57e321bf0826373a695cedd22919570 "$original" | shasum -a 256 --check
)
hdiutil attach -nobrowse -readonly -mountpoint "$mount" "$scratch/$original"
mounted=1
ditto "$mount/OES Toolbox.app" "$app"
hdiutil detach "$mount"
mounted=0
test "$(plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist")" = 1.2.0

# A Mach-O entry point lets the bundle itself carry a hardened runtime signature.
xcrun clang -Wall -Wextra -Werror -O2 -arch arm64 -mmacosx-version-min=11.0 \
  "$repo/scripts/macos-launcher.c" -o "$app/Contents/MacOS/oes-toolbox"

export OES_SIGNING_IDENTITY=-
if [[ "$mode" = release ]]; then
  : "${OES_DEVELOPER_ID_P12:?Codemagic secret is missing}" "${OES_DEVELOPER_ID_PASSWORD:?Codemagic secret is missing}"
  : "${OES_NOTARY_KEY_P8:?Codemagic secret is missing}" "${OES_NOTARY_KEY_ID:?Codemagic secret is missing}"
  : "${OES_NOTARY_ISSUER_ID:?Codemagic secret is missing}"
  umask 077
  printf '%s' "$OES_DEVELOPER_ID_P12" | base64 --decode > "$scratch/signing.p12"
  printf '%s' "$OES_NOTARY_KEY_P8" | base64 --decode > "$scratch/notary.p8"
  umask 022
  keychain initialize
  keychain add-certificates --certificate "$scratch/signing.p12" \
    --certificate-password @env:OES_DEVELOPER_ID_PASSWORD
  rm -f "$scratch/signing.p12"
  OES_SIGNING_IDENTITY=$(security find-identity -v -p codesigning |
    awk '/"Developer ID Application:/ {print $2; matches++} END {if (matches != 1) exit 1}')
fi
python3 "$repo/scripts/sign-macos-bundle.py" "$app"

notarize() {
  local artifact=$1 submission status=0
  xcrun notarytool submit "$artifact" "${credentials[@]}" --wait --output-format json > "$scratch/notary.json" || status=$?
  cat "$scratch/notary.json"
  if [[ "$status" -ne 0 ]] || [[ "$(plutil -extract status raw "$scratch/notary.json")" != Accepted ]]; then
    if submission=$(plutil -extract id raw "$scratch/notary.json"); then
      xcrun notarytool log "$submission" "${credentials[@]}" || true
    fi
    return 1
  fi
}

if [[ "$mode" = release ]]; then
  credentials=(--key "$scratch/notary.p8" --key-id "$OES_NOTARY_KEY_ID" --issuer "$OES_NOTARY_ISSUER_ID")
  ditto -c -k --keepParent "$app" "$scratch/OES-Toolbox-app.zip"
  notarize "$scratch/OES-Toolbox-app.zip"
  xcrun stapler staple "$app"
  xcrun stapler validate "$app"
fi

ln -s /Applications "$stage/Applications"
name=OES-Toolbox-macOS-arm64-notarized.dmg
image="$scratch/$name"
hdiutil create -format UDZO -volname 'OES Toolbox' -srcfolder "$stage" "$image"

if [[ "$mode" = release ]]; then
  codesign --force --timestamp --sign "$OES_SIGNING_IDENTITY" "$image"
  notarize "$image"
  xcrun stapler staple "$image"
  xcrun stapler validate "$image"
  codesign --verify --strict --verbose "$image"
  spctl --assess --type open --context context:primary-signature --verbose=4 "$image"
fi

hdiutil verify "$image"
hdiutil attach -nobrowse -readonly -mountpoint "$mount" "$image"
mounted=1
test "$(readlink "$mount/Applications")" = /Applications
ditto "$mount/OES Toolbox.app" "$installed"
hdiutil detach "$mount"
mounted=0
codesign --verify --deep --strict --verbose "$installed"
if [[ "$mode" = release ]]; then
  xcrun stapler validate "$installed"
  spctl --assess --type execute --verbose=4 "$installed" 2>&1 | tee "$scratch/gatekeeper.txt"
  grep -F 'source=Notarized Developer ID' "$scratch/gatekeeper.txt"
  syspolicy_check distribution "$installed"
  # Apply a download quarantine marker to exercise normal first-launch checks.
  xattr -w com.apple.quarantine "0081;$(printf '%x' "$(date +%s)");Safari;$(uuidgen)" "$installed"
fi

runtime="$installed/Contents/Resources/runtime/bin/python3"
"$runtime" -I -c 'import platform; assert platform.machine() == "arm64"; print(platform.platform())'
QT_QPA_PLATFORM=cocoa "$runtime" -I "$repo/tests/smoke_desktop.py" arm64 1.2.0
open -n -W --stdout "$log" --stderr "$log" "$installed" --args --show-help &
open_pid=$!
for attempt in {1..20}; do
  kill -0 "$open_pid"
  if app_pid=$(pgrep -f '[-]I -m OES_toolbox --show-help'); then break; fi
  sleep 1
done
test -n "$app_pid"
sleep 5
kill -0 "$open_pid"
kill -0 "$app_pid"
kill "$app_pid"
wait "$open_pid"
app_pid=
echo 'Installed app and help launched natively through Launch Services.'

if [[ "$mode" = release ]]; then
  output="$repo/notarized"
  mkdir -p "$output"
  cp "$image" "$output/$name"
  (cd "$output"; shasum -a 256 "$name" > "$name.sha256"; shasum -a 256 --check "$name.sha256")
fi
