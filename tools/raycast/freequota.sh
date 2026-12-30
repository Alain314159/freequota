#!/bin/bash
# @raycast.title FreeQuota search
# @raycast.mode fullOutput
# @raycast.argument1 { "type": "text", "placeholder": "service or category" }
python3 "$(dirname "$0")/../../scripts/freequota_cli.py" "$1"
