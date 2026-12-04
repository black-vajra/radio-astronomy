#!/usr/bin/env bash

set -euo pipefail

cd /home/sable/radio-live

exec python3 -u -B scripts/radio_watch.py "$@"
