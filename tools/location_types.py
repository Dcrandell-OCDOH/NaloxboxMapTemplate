"""
Gives each location type in the Excel file its own map icon (up to 20), and decides
whether its pins get a "Notify to Restock" button.

How an icon is chosen for a type:
  1. The icon picked for it in Setup Map ("Location types & icons").
  2. Otherwise the icon it had after the last update, so pins don't change.
  3. Otherwise an icon that fits its name ("Walgreens Pharmacy" → pill).
  4. Otherwise the next unused icon (plain shapes first).
Types beyond the 20 icons all share a plain gray pin.

The icons themselves are drawn by assets/icons.js; the names below must match the ones there.
"""

from __future__ import annotations

import re
from typing import Optional

MAX_TYPES = 20
OTHER_ICON = "point"  # plain gray pin shared by any types beyond the 20

# Checked top to bottom, so more specific matches come first
# ("Narcan Vending Machine" → vending, "Health Department" → health, not government).
KEYWORD_ICONS: list[tuple[str, tuple[str, ...]]] = [
    ("package", ("vending", "machine", "kiosk", "dispenser")),
    ("first-aid-kit", ("naloxbox", "nalox", "narcan")),
    ("needle", ("harm reduction", "syringe", "needle", "ssp", "exchange")),
    ("heart-handshake", ("oppp", "oopp", "overdose", "opioid", "support", "peer", "recovery",
                         "treatment", "counseling", "rehab")),
    ("pill", ("pharmacy", "pharmacies", "drugstore", "drug store", "cvs", "walgreens", "rite aid")),
    ("building-hospital", ("hospital", "emergency", "er", "medical center")),
    ("medical-cross", ("clinic", "health", "medical", "doctor", "urgent", "fqhc", "nurse")),
    ("flame", ("fire", "ems", "ambulance", "rescue")),
    ("shield", ("police", "sheriff", "trooper", "law enforcement", "public safety", "security",
                "jail", "correction", "probation")),
    ("books", ("library", "libraries")),
    ("school", ("school", "college", "university", "campus", "academy", "education", "student")),
    ("home", ("shelter", "housing", "home", "residence", "motel", "hotel")),
    ("users-group", ("community", "center", "centre", "youth", "senior", "family", "ymca", "club",
                     "church", "faith", "temple", "mosque", "synagogue", "worship", "ministry")),
    ("building-bank", ("government", "county", "town", "city", "village", "municipal", "office",
                       "department", "dmv", "hall", "court")),
    ("building-store", ("business", "store", "shop", "retail", "market", "deli", "gas", "convenience",
                        "bar", "restaurant", "cafe", "diner", "food", "pantry", "grocery")),
]
# Plain shapes for types whose name doesn't suggest anything
GENERIC_ICONS = ("star", "diamond", "triangle", "square", "hexagon")
ALL_ICONS = tuple(icon for icon, _ in KEYWORD_ICONS) + GENERIC_ICONS
assert len(ALL_ICONS) == MAX_TYPES

# What each icon is called in Setup Map's icon picker
ICON_LABELS = {
    "first-aid-kit": "First-aid kit",
    "package": "Vending machine",
    "needle": "Syringe",
    "heart-handshake": "Support",
    "pill": "Pharmacy",
    "building-hospital": "Hospital",
    "medical-cross": "Clinic",
    "flame": "Fire / EMS",
    "shield": "Police",
    "books": "Library",
    "school": "School",
    "home": "Housing",
    "users-group": "Community",
    "building-bank": "Government",
    "building-store": "Business",
    "star": "Star",
    "diamond": "Diamond",
    "triangle": "Triangle",
    "square": "Square",
    "hexagon": "Hexagon",
    OTHER_ICON: "Plain gray",
}
assert set(ICON_LABELS) == set(ALL_ICONS) | {OTHER_ICON}

# Types whose name suggests one of these icons hold naloxone, so their pins get a
# "Notify to Restock" button unless that is turned off in Setup Map.
RESTOCK_ICONS = ("first-aid-kit", "package")


def type_key(name: str) -> str:
    """'  NaloxBox ' and 'naloxbox' are the same type."""
    return " ".join(str(name).split()).casefold()


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.casefold())


def _matches(words: list[str], keyword: str) -> bool:
    parts = keyword.split()
    if len(parts) > 1:
        return any(words[i:i + len(parts)] == parts for i in range(len(words) - len(parts) + 1))
    if len(keyword) >= 4:  # "fire" also matches "firehouse"
        return any(word.startswith(keyword) for word in words)
    return any(word in (keyword, keyword + "s") for word in words)  # short ones must match exactly


def suggest_icon(type_name: str) -> Optional[str]:
    words = _words(type_name)
    for icon, keywords in KEYWORD_ICONS:
        if any(_matches(words, keyword) for keyword in keywords):
            return icon
    return None


def suggest_restock(type_name: str) -> bool:
    """Naloxbox, Narcan vending machine, … → True. Pharmacy, Library, … → False."""
    return suggest_icon(type_name) in RESTOCK_ICONS


def assign_icons(
    type_names: list[str],
    previous: Optional[dict[str, str]] = None,
    picked: Optional[dict[str, str]] = None,
) -> dict[str, str]:
    """Pick an icon for each type name. `type_names` must already be de-duplicated.

    `picked` (chosen in Setup Map) and `previous` (from the last update) both map
    type_key(name) → icon. Returns {type name: icon}.
    """
    previous = previous or {}
    picked = picked or {}
    chosen: dict[str, str] = {}
    used: set[str] = set()

    def take(name: str, icon: str) -> None:
        chosen[name] = icon
        used.add(icon)

    # A gray pin is never kept on purpose: it is only for types beyond the 20 icons,
    # so a type that had one gets a real icon as soon as one is free.
    for name in type_names:  # 1. the icon picked in Setup Map
        icon = picked.get(type_key(name))
        if icon in ALL_ICONS and icon not in used:
            take(name, icon)

    for name in type_names:  # 2. keep last update's icon
        icon = previous.get(type_key(name))
        if name not in chosen and icon in ALL_ICONS and icon not in used:
            take(name, icon)

    for name in type_names:  # 3. an icon that fits the name
        if name not in chosen:
            icon = suggest_icon(name)
            if icon and icon not in used:
                take(name, icon)

    spare = [icon for icon in dict.fromkeys(GENERIC_ICONS + ALL_ICONS) if icon not in used]
    for name in type_names:  # 4. whatever is left, then the shared gray pin
        if name not in chosen:
            if spare:
                take(name, spare.pop(0))
            else:
                chosen[name] = OTHER_ICON
    return chosen
