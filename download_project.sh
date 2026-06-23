#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ZIP_NAME="AsystentProtokolow.zip"
ZIP_PATH="${SCRIPT_DIR}/${ZIP_NAME}"

cd "${SCRIPT_DIR}"

if ! command -v zip >/dev/null 2>&1; then
  echo "Error: zip command is not installed." >&2
  exit 1
fi

rm -f "${ZIP_PATH}"

zip -r "${ZIP_NAME}" . \
  -x "./${ZIP_NAME}" \
  -x "./.git/*" \
  -x "./__pycache__/*" \
  -x "*/__pycache__/*"

echo "Created ${ZIP_PATH}"
