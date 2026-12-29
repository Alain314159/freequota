#!/usr/bin/env python3
"""Pipeline authority switch (Alain 2026-12-29).

observatorio-main (default, data/pipeline-mode.json): the observatorio
is the main review-queue source; the old bot (check/triage/ai_label)
runs in shadow for comparison with NO discard, suppression or
publishing authority. bot-main restores the old authority (rollback).
FREEQUOTA_PIPELINE_MODE overrides the file (used by rollback tests).
Neither mode ever autopublishes services.json changes.
"""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODES = ("observatorio-main", "bot-main")


def pipeline_mode() -> str:
    env = os.environ.get("FREEQUOTA_PIPELINE_MODE", "").strip()
    if env in MODES:
        return env
    try:
        mode = json.loads(
            (ROOT / "data" / "pipeline-mode.json").read_text(
                encoding="utf-8")).get("mode")
    except (OSError, ValueError):
        mode = None
    return mode if mode in MODES else "observatorio-main"


def old_bot_shadow() -> bool:
    return pipeline_mode() == "observatorio-main"
