#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(tr -d '[:space:]' < VERSION)
arch=$(uname -m)
[[ "$arch" == "$1" ]]
mkdir -p release build/dmg
ditto out/Jilu.app build/dmg/Jilu.app
ln -s /Applications build/dmg/Applications
codesign --force --deep --sign - build/dmg/Jilu.app
codesign --verify --deep --strict --verbose=2 build/dmg/Jilu.app
image="release/Jilu-$version-macOS-$arch.dmg"
hdiutil create -volname Jilu -srcfolder build/dmg -format UDZO -ov "$image"
mountpoint=$(mktemp -d)
hdiutil attach -readonly -nobrowse -mountpoint "$mountpoint" "$image"
trap 'hdiutil detach "$mountpoint"' EXIT
ditto "$mountpoint/Jilu.app" "$RUNNER_TEMP/Jilu.app"
codesign --verify --deep --strict "$RUNNER_TEMP/Jilu.app"
"$RUNNER_TEMP/Jilu.app/Contents/MacOS/Jilu" --self-test || {
    cat self-test-error.log
    exit 1
}
echo 'Installed application passed HTTP, UI and media tests'
