"""
Turns the NaloxBox locations Excel file into the GeoJSON file the map reads.

Used by the Setup Map wizard ("Update map locations"), or run directly from the project folder:

    python tools/AutoGeo.py                                  # uses the project's own files
    python tools/AutoGeo.py "My Locations.xlsx"              # a different Excel file
    python tools/AutoGeo.py "My Locations.xlsx" "out.geojson"
"""

from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import dataclass, field

import geojson
import pandas as pd

from location_types import OTHER_ICON, assign_icons, suggest_restock, type_key

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # this file lives in tools/
DEFAULT_EXCEL = os.path.join(PROJECT_ROOT, "Locations File for Naloxbox.xlsx")
DEFAULT_GEOJSON = os.path.join(PROJECT_ROOT, "data", "Extended_GeoJSON_Locations.geojson")
DEFAULT_PROPERTIES = ["name", "address", "narcanlocation", "hours", "location_type"]


@dataclass
class SkippedRow:
    excel_row: int  # row number as shown in Excel (the heading row is row 1)
    name: str
    reason: str


@dataclass
class LocationType:
    name: str
    icon: str  # an icon name from assets/icons.js
    count: int
    restock: bool = False  # pins get a "Notify to Restock" button
    is_new: bool = False  # not on the map before this update


@dataclass
class UpdateSummary:
    written: int
    skipped: list[SkippedRow] = field(default_factory=list)
    types: list[LocationType] = field(default_factory=list)

    @property
    def types_sharing_gray_pin(self) -> list[str]:
        """Types beyond the first 20, which don't get their own icon."""
        return [t.name for t in self.types if t.icon == OTHER_ICON]

    @property
    def new_types(self) -> list[str]:
        return [t.name for t in self.types if t.is_new]


def _normalize(label) -> str:
    """'Narcan Location', 'narcan_location ' and 'NarcanLocation' all become 'narcanlocation'."""
    return "".join(ch for ch in str(label).lower() if ch.isalnum())


def _match_columns(df: pd.DataFrame, wanted: list[str]) -> pd.DataFrame:
    """Rename headings like 'Latitude' or 'Narcan Location' to the names the map expects."""
    lookup: dict[str, str] = {}
    for col in df.columns:
        lookup.setdefault(_normalize(col), col)
    renames = {}
    for name in wanted:
        if name in df.columns:
            continue
        actual = lookup.get(_normalize(name))
        if actual is not None:
            renames[actual] = name
    return df.rename(columns=renames)


def _cell_text(value) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def _coordinate(raw, label: str, low: float, high: float) -> tuple[float | None, str | None]:
    """Return (number, problem). Exactly one of them is None."""
    text = _cell_text(raw)
    if not text:
        return None, f"{label} is blank"
    try:
        number = float(text)
    except ValueError:
        return None, f"{label} “{text}” is not a number"
    if math.isnan(number) or not low <= number <= high:
        return None, f"{label} {text} is out of range ({low:g} to {high:g})"
    return number, None


def _previous_settings(path: str) -> dict[str, dict]:
    """Each type's icon and restock setting after the last update, keyed by type_key(name),
    so pins keep the same look. Files from before restock settings have no "restock"."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return {
            type_key(t["name"]): {"icon": t.get("icon"), "restock": t.get("restock")}
            for t in data.get("location_types", [])
        }
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


def _write_atomically(path: str, data) -> None:
    """Write to a temporary file first so a failure never leaves a half-written map file."""
    tmp = f"{path}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            geojson.dump(data, f)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def update_geojson_from_excel(
    excel_path,
    output_geojson_path,
    properties_columns=None,
    lat_col="latitude",
    lon_col="longitude",
    default_location_type=None,
    type_settings=None,
    dry_run=False,
) -> UpdateSummary:
    """Rebuild the map's locations file from the Excel sheet.

    Rows with a missing or invalid latitude/longitude are left off and listed in the
    returned summary. If no row is usable, nothing is written and ValueError is raised,
    so a wrong or empty spreadsheet can't wipe the map.

    type_settings: {type_key(name): {"icon": ..., "restock": True/False}} chosen in Setup Map.
    Types not in it keep their settings from the last update, or get suggested ones.
    dry_run: read the Excel file and report what the map would show, without writing anything.
    """
    properties_columns = list(properties_columns or DEFAULT_PROPERTIES)

    df = pd.read_excel(excel_path)
    df = _match_columns(df, [*properties_columns, lat_col, lon_col])

    missing = [col for col in (lat_col, lon_col) if col not in df.columns]
    if missing:
        raise ValueError(
            f"The Excel file has no “{'” or “'.join(missing)}” column.\n\n"
            "The first row of the sheet must have these headings:\n"
            + ", ".join([*properties_columns, lat_col, lon_col])
        )
    for col in properties_columns:
        if col not in df.columns:
            df[col] = ""

    features = []
    skipped: list[SkippedRow] = []
    type_names: dict[str, str] = {}  # type_key → name as first written in the sheet
    counts: dict[str, int] = {}
    for position, (_, row) in enumerate(df.iterrows()):
        excel_row = position + 2  # +1 for the heading row, +1 because Excel counts from 1
        props = {col: _cell_text(row[col]) for col in properties_columns}
        lat_text, lon_text = _cell_text(row[lat_col]), _cell_text(row[lon_col])

        if not lat_text and not lon_text and not any(props.values()):
            continue  # completely empty row

        lat, lat_problem = _coordinate(row[lat_col], "latitude", -90, 90)
        lon, lon_problem = _coordinate(row[lon_col], "longitude", -180, 180)
        problem = lat_problem or lon_problem
        if problem:
            label = props.get("name") or props.get("address") or "no name"
            skipped.append(SkippedRow(excel_row, label, problem))
            continue

        # Blank types use the default; "naloxbox" and "NaloxBox " count as the same type
        type_name = " ".join((props.get("location_type") or default_location_type or "Location").split())
        type_name = type_names.setdefault(type_key(type_name), type_name)
        props["location_type"] = type_name
        counts[type_name] = counts.get(type_name, 0) + 1

        features.append(geojson.Feature(geometry=geojson.Point((lon, lat)), properties=props))

    if not features:
        raise ValueError(
            "No locations with a valid latitude and longitude were found in the Excel file, "
            "so the map was left as it was.\n\n"
            "Check that you picked the right file and that the latitude/longitude columns are filled in."
        )

    names = list(type_names.values())
    picked = type_settings or {}
    previous = _previous_settings(output_geojson_path)
    icons = assign_icons(
        names,
        previous={key: s["icon"] for key, s in previous.items()},
        picked={key: s.get("icon") for key, s in picked.items()},
    )

    def restock(name: str) -> bool:
        for settings in (picked, previous):
            value = settings.get(type_key(name), {}).get("restock")
            if isinstance(value, bool):
                return value
        return suggest_restock(name)

    types = [
        LocationType(
            name, icons[name], counts[name],
            restock=restock(name), is_new=type_key(name) not in previous,
        )
        for name in names
    ]
    summary = UpdateSummary(written=len(features), skipped=skipped, types=types)
    if dry_run:
        return summary

    # The map reads "location_types" to draw each type's pins, legend entry and restock button
    collection = geojson.FeatureCollection(
        features,
        location_types=[{"name": t.name, "icon": t.icon, "restock": t.restock} for t in types],
    )
    _write_atomically(output_geojson_path, collection)
    print(f"GeoJSON file '{output_geojson_path}' has been updated from '{excel_path}' ({len(features)} locations).")
    return summary


if __name__ == "__main__":
    excel = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_EXCEL
    output = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_GEOJSON
    result = update_geojson_from_excel(excel, output, default_location_type="Naloxbox")
    for t in result.types:
        restock = "with restock button" if t.restock else "no restock button"
        print(f"  {t.name}: {t.count} location(s), icon '{t.icon}', {restock}")
    for row in result.skipped:
        print(f"  Skipped row {row.excel_row} ({row.name}): {row.reason}")
