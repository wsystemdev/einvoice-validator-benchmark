#!/bin/sh
# Fetch the pinned upstream sources used by tools/build_corpus.py into vendor/upstream/ (only needed to REBUILD the corpus).
set -eu
cd "$(dirname "$0")/.."
sh harness/fetch.sh
mkdir -p vendor/upstream && cd vendor/upstream
clone() { # url dir ref
  [ -d "$2/.git" ] || git clone -q "$1" "$2"
  git -C "$2" fetch -q --tags origin && git -C "$2" checkout -q "$3"
}
clone https://github.com/ConnectingEurope/eInvoicing-EN16931 cen-repo b17b2695e5e3e021945c38658326b78a76f80f84
clone https://github.com/ZUGFeRD/mustangproject mustang core-2.26.0
if [ ! -d kosit-testsuite/instances ]; then
  curl -fsSL https://github.com/itplr-kosit/xrechnung-testsuite/releases/download/v2026-08-31/xrechnung-3.0.2-testsuite-2026-08-31.zip -o ts.zip
  [ "$(sha256sum ts.zip | cut -d' ' -f1)" = 1e81ef7563e0fa04c0e0b0631318a7e0843a3c0beb57d83ef95ac0c4a095e3d7 ] || { echo "testsuite SHA-256 mismatch" >&2; exit 1; }
  python3 -c "import zipfile; zipfile.ZipFile('ts.zip').extractall('kosit-testsuite')"; rm ts.zip
fi
echo "upstream ready"
