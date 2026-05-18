"""
data_manager.py — Load / save dashboard data (JSON cache + Excel parser)
"""

import json
import pandas as pd
from pathlib import Path
from typing import Optional

# ─── Paths ────────────────────────────────────────────────────────────────────
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
DATA_FILE = DATA_DIR / "dashboard_data.json"

# ─── Default data (used when no file exists yet) ──────────────────────────────
DEFAULT_DATA = {
    "info": {
        "dashTitle": "Drilling & Production Dashboard",
        "date": "16 May 2026",
        "time": "08:00",
        "field": "Al-Qurnayn",
        "well": "Shams",
        "depth": 2100,
        "targetDepth": 3200,
        "layer": "B",
        "operation": "Drilling",
        "rop": "12.4 m/hr",
        "targetFormation": "Yamama",
        "currentIssue": "None",
        "org": "Fields Division",
        "division": "AL-Qurnin Section",
        "contract": "ZhenHua Oil Services",
        "prepared": "Eng.Zainulabdeen",
        "supervised": "Geo.Mustafa Jaed",
        "approved": "Geo.Firas Nazim",
    },
    "tasks": [],
    "fuel": [],
    "layers": [],
    "production": []
}


def load_data() -> dict:
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except:
            return DEFAULT_DATA.copy()
    return DEFAULT_DATA.copy()


def save_data(data: dict):
    DATA_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def parse_excel(file_buffer) -> Optional[dict]:
    """Parse uploaded Excel file into dashboard JSON structure."""
    try:
        xl = pd.ExcelFile(file_buffer)
        result = {}

        # ── info ──────────────────────────────────────────────────────────────
        if "info" in xl.sheet_names:
            df = pd.read_excel(xl, sheet_name="info")
            if {"key", "value"}.issubset(df.columns):
                info_dict = {}
                for _, row in df.dropna(subset=["key"]).iterrows():
                    info_dict[str(row["key"]).strip()] = str(row["value"]).strip() if pd.notna(row["value"]) else "—"
                result["info"] = info_dict

        # ── tasks (Kept in logic just in case it's added back later) ────────
        if "tasks" in xl.sheet_names:
            df = pd.read_excel(xl, sheet_name="tasks").astype(str).fillna("")
            if {"task", "status"}.issubset(df.columns):
                result["tasks"] = df[["task", "status"]].to_dict(orient="records")

        # ── fuel ──────────────────────────────────────────────────────────────
        if "fuel" in xl.sheet_names:
            df = pd.read_excel(xl, sheet_name="fuel")
            if {"date"}.issubset(df.columns):
                df["date"] = df["date"].astype(str).str.strip()
                # إضافة الأعمدة الجديدة إن لم تكن موجودة ووضع القيمة 0 كافتراضي
                for col in ["received", "used", "remaining"]:
                    if col not in df.columns:
                        df[col] = 0
                    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
                result["fuel"] = df[["date", "received", "used", "remaining"]].to_dict(orient="records")

        # ── layers ────────────────────────────────────────────────────────────
        if "layers" in xl.sheet_names:
            needed = {"layer", "name", "top", "bottom", "color"}
            df = pd.read_excel(xl, sheet_name="layers")
            if needed.issubset(df.columns):
                df["layer"] = df["layer"].astype(str).str.strip()
                df["name"] = df["name"].astype(str).str.strip()
                df["color"] = df["color"].astype(str).str.strip()
                df["top"] = pd.to_numeric(df["top"], errors="coerce").fillna(0).astype(int)
                df["bottom"] = pd.to_numeric(df["bottom"], errors="coerce").fillna(0).astype(int)
                result["layers"] = df[list(needed)].to_dict(orient="records")

        # ── production ────────────────────────────────────────────────────────
        if "production" in xl.sheet_names:
            df = pd.read_excel(xl, sheet_name="production").fillna("")
            result["production"] = df.to_dict(orient="records")

        return result
    except Exception as e:
        print("Excel parse error:", e)
        return None