#!/bin/bash
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then
  python3 scripts/sync_local.py
else
  echo 'Python 3 is required: install it from python.org.'
fi
echo
read -r -p 'Press Return to close this window... ' _
