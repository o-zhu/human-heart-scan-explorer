#!/bin/sh
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  printf '%s\n' 'Install Python 3.9+ from https://www.python.org/downloads/ and run this launcher again.'
  printf '%s' 'Press Enter to close: '
  read answer
  exit 1
fi
exec python3 start.py
