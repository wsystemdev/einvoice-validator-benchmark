#!/bin/sh
# Download the pinned third-party artefacts into vendor/ and verify their SHA-256.
set -eu
cd "$(dirname "$0")/.."
mkdir -p vendor
get() { # url file sha256
  if [ -f "vendor/$2" ] && [ "$(sha256sum "vendor/$2" | cut -d' ' -f1)" = "$3" ]; then return 0; fi
  echo "fetching $2"; curl -fsSL "$1" -o "vendor/$2.part"
  [ "$(sha256sum "vendor/$2.part" | cut -d' ' -f1)" = "$3" ] || { echo "SHA-256 mismatch for $2" >&2; rm -f "vendor/$2.part"; exit 1; }
  mv "vendor/$2.part" "vendor/$2"
}
get https://github.com/itplr-kosit/validator/releases/download/v1.6.3/validator-1.6.3-standalone.jar \
    validator-1.6.3-standalone.jar 799e64befca97d4080e03608c80b85dd5a5ecc5f4ae4f35d1116ec2855b9a7c9
get https://github.com/itplr-kosit/validator-configuration-xrechnung/releases/download/v2026-08-31/xrechnung-3.0.2-validator-configuration-2026-08-31.zip \
    xrechnung-3.0.2-validator-configuration-2026-08-31.zip 2530cd107c414511c5d0462ec10f886910395abfca820db82e83d70bf01221a8
get https://github.com/ZUGFeRD/mustangproject/releases/download/core-2.26.0/Mustang-CLI-2.26.0.jar \
    Mustang-CLI-2.26.0.jar 42d7868cb68264874a7b8cab4c3587b03b23ccc7cd72373da917f66758bb9736
if [ ! -f vendor/kosit-config/scenarios.xml ]; then
  python3 - <<'PY'
import zipfile, pathlib
z = zipfile.ZipFile("vendor/xrechnung-3.0.2-validator-configuration-2026-08-31.zip")
z.extractall("vendor/kosit-config")
PY
fi
echo "vendor/ ready"
