# -*- coding: utf-8 -*-
"""共通部品(日付・JSON読み込み)。"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEEKDAYS_JP = ["月", "火", "水", "木", "金", "土", "日"]


def today_jst():
    return (datetime.now(timezone.utc) + timedelta(hours=9)).date()


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))
