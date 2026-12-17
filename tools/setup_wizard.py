#!/usr/bin/env python3
"""
NaloxBox Map Setup Wizard
A guided, non-technical setup flow so any county can configure their map.
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import webbrowser
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Optional


def _python_has_tk(python_exe: str) -> bool:
    try:
        result = subprocess.run(
            [python_exe, "-c", "import tkinter; import _tkinter"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        return result.returncode == 0
    except Exception:
        return False


def _candidate_pythons() -> list[str]:
    seen: set[str] = set()
    candidates: list[str] = []

    def add(path: Optional[str]) -> None:
        if not path:
            return
        resolved = str(Path(path).resolve()) if Path(path).exists() else path
        if resolved in seen:
            return
        seen.add(resolved)
        candidates.append(path)

    add(sys.executable)
    for name in ("python3", "python"):
        add(shutil.which(name))

    # Prefer python.org installers on macOS (they ship with Tk).
    framework_roots = [
        Path("/Library/Frameworks/Python.framework/Versions"),
        Path.home() / "Library/Frameworks/Python.framework/Versions",
    ]
    for root in framework_roots:
        if not root.exists():
            continue
        versions = sorted(
            [p for p in root.iterdir() if p.name[0].isdigit()],
            key=lambda p: p.name,
            reverse=True,
        )
        for version_dir in versions:
            add(str(version_dir / "bin" / "python3"))

    # Common Homebrew locations / python-tk companions
    for path in (
        "/opt/homebrew/bin/python3.13",
        "/opt/homebrew/bin/python3.12",
        "/usr/local/bin/python3.13",
        "/usr/local/bin/python3.12",
        "/usr/bin/python3",
    ):
        add(path)

    return candidates


def ensure_tkinter() -> None:
    """Re-launch with a Python that includes Tk if the current one does not."""
    try:
        import tkinter  # noqa: F401
        import _tkinter  # noqa: F401
        return
    except ModuleNotFoundError:
        pass

    for candidate in _candidate_pythons():
        if candidate == sys.executable:
            continue
        if not Path(candidate).exists() and not shutil.which(candidate):
            continue
        if _python_has_tk(candidate):
            os.execv(candidate, [candidate, str(Path(__file__).resolve()), *sys.argv[1:]])

    message = (
        "This Python install cannot open the setup window (missing Tk / _tkinter).\n\n"
        "Fix (pick one):\n"
        "• Mac (recommended): install Python from https://www.python.org/downloads/\n"
        "  then run Setup Map.command again\n"
        "• Mac (Homebrew): brew install python-tk@3.12\n"
        "  then run: /opt/homebrew/bin/python3.12 tools/setup_wizard.py\n"
        "• Windows: reinstall Python from python.org and enable Tcl/Tk\n"
    )
    print(message, file=sys.stderr)
    if sys.platform == "darwin":
        try:
            subprocess.run(
                [
                    "osascript",
                    "-e",
                    'display dialog "This Python cannot open the setup window '
                    '(missing Tk).\n\nInstall Python from python.org, then try again." '
                    'buttons {"Open Download Page", "OK"} default button 1 '
                    'with title "NaloxBox Map Setup"',
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
            # Always offer the download page on failure for non-tech users
            webbrowser.open("https://www.python.org/downloads/")
        except Exception:
            pass
    raise SystemExit(1)


ensure_tkinter()

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from install_tools import InstallError, install_requirements, missing_packages
from location_types import ALL_ICONS, ICON_LABELS, OTHER_ICON, type_key

PROJECT_ROOT = Path(__file__).resolve().parent.parent  # this file lives in tools/
PIN_IMAGES_DIR = Path(__file__).resolve().parent / "pin_images"  # made by make_pin_images.py
DATA_DIR = PROJECT_ROOT / "data"
CONFIG_PATH = PROJECT_ROOT / "config.js"
# Optional: a Mapbox token kept on this computer only (for demos; see the README).
# While this file exists, the token is saved here and config.js is left without one.
LOCAL_CONFIG_PATH = PROJECT_ROOT / "config.local.js"
BORDER_PATH = DATA_DIR / "CountyBorder.geojson"
LOCATIONS_GEOJSON = DATA_DIR / "Extended_GeoJSON_Locations.geojson"
DEFAULT_EXCEL = PROJECT_ROOT / "Locations File for Naloxbox.xlsx"


def project_path(path: Path) -> str:
    """Path as the user sees it in the project folder, e.g. 'data/CountyBorder.geojson'."""
    return path.relative_to(PROJECT_ROOT).as_posix()

US_STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
    "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia",
    "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
    "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
    "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire",
    "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota",
    "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina",
    "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia",
    "Washington", "West Virginia", "Wisconsin", "Wyoming",
]

# All 62 counties of New York State
NY_COUNTIES = [
    "Albany County",
    "Allegany County",
    "Bronx County",
    "Broome County",
    "Cattaraugus County",
    "Cayuga County",
    "Chautauqua County",
    "Chemung County",
    "Chenango County",
    "Clinton County",
    "Columbia County",
    "Cortland County",
    "Delaware County",
    "Dutchess County",
    "Erie County",
    "Essex County",
    "Franklin County",
    "Fulton County",
    "Genesee County",
    "Greene County",
    "Hamilton County",
    "Herkimer County",
    "Jefferson County",
    "Kings County",
    "Lewis County",
    "Livingston County",
    "Madison County",
    "Monroe County",
    "Montgomery County",
    "Nassau County",
    "New York County",
    "Niagara County",
    "Oneida County",
    "Onondaga County",
    "Ontario County",
    "Orange County",
    "Orleans County",
    "Oswego County",
    "Otsego County",
    "Putnam County",
    "Queens County",
    "Rensselaer County",
    "Richmond County",
    "Rockland County",
    "Saratoga County",
    "Schenectady County",
    "Schoharie County",
    "Schuyler County",
    "Seneca County",
    "St. Lawrence County",
    "Steuben County",
    "Suffolk County",
    "Sullivan County",
    "Tioga County",
    "Tompkins County",
    "Ulster County",
    "Warren County",
    "Washington County",
    "Wayne County",
    "Westchester County",
    "Wyoming County",
    "Yates County",
]

CONFIG_JS_TEMPLATE = """// Configuration written by setup_wizard.py
window.APP_CONFIG = {{
  mapboxToken: {token},
  county: {county},
  state: {state},
  mapTitle: {map_title},
  feedbackSurveyUrl: {feedback},
  naloxoneInfoUrl: {naloxone},
  restockFormspreeUrl: {restock}
}};
"""


LOCAL_CONFIG_TEMPLATE = """// Mapbox token for THIS COMPUTER ONLY (written by setup_wizard.py).
// This file is never uploaded (it is listed in .gitignore), and the map only reads it when
// it is opened on this computer, e.g. Setup Map's preview. Delete this file to go back to
// keeping the token in config.js.
window.APP_CONFIG = Object.assign(window.APP_CONFIG || {{}}, {{
  mapboxToken: {token}
}});
"""


def js_string(value: str) -> str:
    return json.dumps("" if value is None else str(value).strip())


def token_stays_local() -> bool:
    return LOCAL_CONFIG_PATH.exists()


def token_problem(token: str) -> Optional[str]:
    """Why a pasted token can't be used, or None if it looks fine."""
    if token.strip().startswith("sk."):
        return (
            "This is a secret token (it starts with sk.). Secret tokens must never be put on a website.\n\n"
            "On the Mapbox Access tokens page, copy your Default public token instead. It starts with pk."
        )
    return None


def write_config_js(
    token: str,
    county: str,
    state: str,
    map_title: str = "",
    feedback: str = "",
    naloxone: str = "",
    restock: str = "",
) -> None:
    title = map_title.strip() or f"{county} NaloxBox Map".strip()
    local = token_stays_local()
    content = CONFIG_JS_TEMPLATE.format(
        token=js_string("" if local else token),
        county=js_string(county),
        state=js_string(state),
        map_title=js_string(title),
        feedback=js_string(feedback),
        naloxone=js_string(naloxone),
        restock=js_string(restock),
    )
    if local:
        LOCAL_CONFIG_PATH.write_text(LOCAL_CONFIG_TEMPLATE.format(token=js_string(token)), encoding="utf-8")
    CONFIG_PATH.write_text(content, encoding="utf-8")


def _read_js_strings(path: Path, values: dict) -> None:
    """Fill `values` with the  key: "text"  pairs found in a config file (lightweight parse)."""
    import re

    text = path.read_text(encoding="utf-8")
    for key in values:
        match = re.search(rf'{key}\s*:\s*"((?:\\.|[^"\\])*)"', text)
        if match:
            values[key] = bytes(match.group(1), "utf-8").decode("unicode_escape")


def load_existing_config() -> dict:
    defaults = {
        "mapboxToken": "",
        "county": "",
        "state": "",
        "mapTitle": "",
        "feedbackSurveyUrl": "",
        "naloxoneInfoUrl": "",
        "restockFormspreeUrl": "",
    }
    if CONFIG_PATH.exists():
        _read_js_strings(CONFIG_PATH, defaults)
    if token_stays_local():
        local = {"mapboxToken": ""}
        _read_js_strings(LOCAL_CONFIG_PATH, local)
        defaults["mapboxToken"] = local["mapboxToken"]
    return defaults


def has_existing_setup(cfg: dict) -> bool:
    """True when this folder already looks like a configured county map."""
    return bool((cfg.get("county") or "").strip() and (cfg.get("state") or "").strip())


def count_map_pins() -> Optional[int]:
    """How many locations the map currently shows, or None if the file can't be read."""
    try:
        data = json.loads(LOCATIONS_GEOJSON.read_text(encoding="utf-8"))
        return len(data.get("features", []))
    except Exception:
        return None


def excel_looks_open(path: Path) -> bool:
    """Excel keeps a hidden '~$<name>' file next to a workbook while it is open."""
    return (path.parent / f"~${path.name}").exists()


def skipped_rows_text(summary) -> str:
    if not summary.skipped:
        return ""
    lines = [f"•  Row {row.excel_row} ({row.name}): {row.reason}" for row in summary.skipped[:10]]
    if len(summary.skipped) > 10:
        lines.append(f"…and {len(summary.skipped) - 10} more")
    count = len(summary.skipped)
    return (
        f"{count} row{'s were' if count != 1 else ' was'} left off the map. "
        "Fix these in Excel, save, and update again:\n\n" + "\n".join(lines)
    )


def location_types_text(summary) -> str:
    """'Location types on the map:' list, plus a note if there are more than 20."""
    extra = summary.types_sharing_gray_pin

    def line(t) -> str:
        notes = [n for n, on in (("gray pin", t.name in extra), ("restock button", t.restock)) if on]
        return f"•  {t.name}: {t.count}" + (f"  ({', '.join(notes)})" if notes else "")

    lines = [line(t) for t in summary.types]
    text = "Location types on the map:\n" + "\n".join(lines)
    if extra:
        text += (
            f"\n\nThe map has icons for 20 location types. These {len(extra)} share a plain gray pin: "
            + ", ".join(extra)
            + ".\nTo give every type its own icon, combine similar types in the location_type column."
        )
    return text


def type_settings_of(types) -> dict:
    """The icon and restock choices to pass to AutoGeo, keyed by type_key(name)."""
    return {type_key(t.name): {"icon": t.icon, "restock": t.restock} for t in types}


RESTOCK_HINT = (
    "Restock button: adds “Notify to Restock” to that type’s pins, so visitors can tell "
    "your team when it is empty. Turn it on for places your team refills."
)


def friendly_location_error(exc: BaseException) -> str:
    text = str(exc)
    if isinstance(exc, PermissionError):
        return (
            "A file is locked by another program — usually because it is open in Excel.\n"
            "Save and close the file in Excel, then try again.\n\n"
            f"Details: {text}"
        )
    if isinstance(exc, FileNotFoundError):
        return f"Could not find the file:\n{exc.filename or text}"
    if isinstance(exc, zipfile.BadZipFile) or "xlrd" in text or "format cannot be determined" in text:
        return (
            "This file is not saved as a modern Excel workbook (.xlsx).\n"
            "In Excel choose File → Save As → Excel Workbook (.xlsx), then try again."
        )
    if isinstance(exc, ModuleNotFoundError):
        return "A helper tool is missing. Click “Check / install helper tools”, then try again."
    return text


class PreviewServer:
    def __init__(self, root: Path, port: int = 8765):
        self.root = root
        self.port = port
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> str:
        if self._httpd:
            return f"http://127.0.0.1:{self.port}/index.html"

        root = self.root

        class Handler(SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(root), **kwargs)

            def log_message(self, format, *args):  # noqa: A003
                return

            def end_headers(self):
                # Never let the browser reuse old copies, so updated pins show on refresh
                self.send_header("Cache-Control", "no-store")
                super().end_headers()

        # Find a free-ish port if needed
        for candidate in range(self.port, self.port + 20):
            try:
                httpd = ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
                self.port = candidate
                self._httpd = httpd
                break
            except OSError:
                continue
        if not self._httpd:
            raise RuntimeError("Could not start a local preview server.")

        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return f"http://127.0.0.1:{self.port}/index.html"

    def stop(self) -> None:
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None


class TaskDialog(tk.Toplevel):
    """A 'please wait' window that runs slow work in the background so the app never freezes.

    `work` receives a `log(line)` function and runs on a worker thread, so it must not touch
    any Tk widgets. After the window closes, check `.error` / `.result`.
    """

    def __init__(
        self,
        parent: tk.Tk,
        title: str,
        message: str,
        work: Callable[[Callable[[str], None]], object],
        show_log: bool = False,
    ):
        super().__init__(parent)
        self.title(title)
        self.configure(bg="#ffffff")
        self.transient(parent)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", lambda: None)  # can't be closed mid-task

        self.result: object = None
        self.error: Optional[BaseException] = None
        self._queue: "queue.Queue[tuple[str, object]]" = queue.Queue()

        frame = ttk.Frame(self, style="Card.TFrame", padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=message, style="Body.TLabel", wraplength=460, justify="left").pack(anchor="w")
        self.bar = ttk.Progressbar(frame, mode="indeterminate", length=460)
        self.bar.pack(fill="x", pady=(14, 0))
        self.bar.start(12)

        self.log_box: Optional[tk.Text] = None
        if show_log:
            ttk.Label(frame, text="Details", style="Hint.TLabel").pack(anchor="w", pady=(14, 2))
            self.log_box = tk.Text(
                frame, height=9, width=64, wrap="word", state="disabled",
                font="TkFixedFont", bg="#f7f4ef", fg="#334155", relief="flat",
            )
            self.log_box.pack(fill="both", expand=True)

        center_over(self, parent)
        make_modal(self)  # block clicks on the main window while working

        threading.Thread(target=self._run, args=(work,), daemon=True).start()
        self.after(100, self._poll)

    def _run(self, work: Callable[[Callable[[str], None]], object]) -> None:
        try:
            result = work(lambda line: self._queue.put(("log", line)))
            self._queue.put(("done", result))
        except BaseException as exc:  # report every failure back to the UI thread
            self._queue.put(("error", exc))

    def _poll(self) -> None:
        try:
            while True:
                kind, payload = self._queue.get_nowait()
                if kind == "log":
                    self._append_log(str(payload))
                    continue
                if kind == "done":
                    self.result = payload
                else:
                    self.error = payload  # type: ignore[assignment]
                self.bar.stop()
                self.grab_release()
                self.destroy()
                return
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _append_log(self, line: str) -> None:
        if self.log_box is None:
            return
        self.log_box.configure(state="normal")
        self.log_box.insert("end", line + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")


def center_over(window: tk.Toplevel, parent: tk.Misc) -> None:
    window.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - window.winfo_reqwidth()) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - window.winfo_reqheight()) // 3
    window.geometry(f"+{max(x, 0)}+{max(y, 0)}")


def make_modal(window: tk.Toplevel) -> None:
    """Block clicks on the windows behind until this one closes."""
    try:
        window.wait_visibility()
        window.grab_set()
    except tk.TclError:
        pass


class PinImages:
    """The pin pictures in tools/pin_images, loaded once.

    Older Tk (8.5) can't read PNG pictures; `get` then returns None and the screens just
    name the icon instead.
    """

    def __init__(self, master: tk.Misc):
        self.master = master
        self._cache: dict[str, Optional[tk.PhotoImage]] = {}  # kept so Tk doesn't drop them

    def get(self, icon: str) -> Optional[tk.PhotoImage]:
        if icon not in self._cache:
            try:
                self._cache[icon] = tk.PhotoImage(master=self.master, file=str(PIN_IMAGES_DIR / f"{icon}.png"))
            except tk.TclError:
                self._cache[icon] = None
        return self._cache[icon]


class ScrollFrame(ttk.Frame):
    """A white area whose contents (put them in `.inner`) scroll with the mouse wheel."""

    _wheel_bound = False

    def __init__(self, parent: tk.Misc):
        super().__init__(parent, style="Card.TFrame")
        self.canvas = tk.Canvas(self, background="#ffffff", highlightthickness=0, borderwidth=0)
        bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner = ttk.Frame(self.canvas, style="Card.TFrame")
        window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(window, width=e.width))

        if not ScrollFrame._wheel_bound:  # one handler for every list, in every window
            ScrollFrame._wheel_bound = True
            for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                self.bind_all(sequence, ScrollFrame._on_wheel, add="+")

    @staticmethod
    def _on_wheel(event) -> None:
        try:
            widget = event.widget.winfo_containing(event.x_root, event.y_root)
        except (AttributeError, KeyError, tk.TclError):
            return
        while widget is not None and not isinstance(widget, ScrollFrame):
            widget = widget.master
        if widget is None or widget.canvas.yview() == (0.0, 1.0):
            return
        if event.num == 4:
            steps = -1
        elif event.num == 5:
            steps = 1
        elif sys.platform == "darwin":
            steps = -event.delta
        else:  # Windows reports multiples of 120
            steps = int(-event.delta / 120) or (-1 if event.delta > 0 else 1)
        widget.canvas.yview_scroll(steps, "units")


class IconPicker(tk.Toplevel):
    """Grid of the 20 map icons. After it closes, `.choice` is the picked icon (or None)."""

    COLUMNS = 5

    def __init__(self, parent: tk.Misc, type_name: str, current: str, owners: dict[str, str], pins: PinImages):
        super().__init__(parent)
        self.title("Choose an icon")
        self.configure(bg="#ffffff")
        self.transient(parent)
        self.resizable(False, False)
        self.choice: Optional[str] = None

        frame = ttk.Frame(self, style="Card.TFrame", padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=f"Choose an icon for “{type_name}”", style="Body.TLabel").pack(anchor="w")
        ttk.Label(
            frame,
            text="An icon that another type already uses shows that type’s name. "
            "Picking it swaps the two types’ icons.",
            style="Hint.TLabel",
            wraplength=560,
        ).pack(anchor="w", pady=(4, 12))

        grid = ttk.Frame(frame, style="Card.TFrame")
        grid.pack()
        for i, icon in enumerate(ALL_ICONS):
            if icon == current:
                note = "(current)"
            elif icon in owners:
                note = "Used by " + owners[icon]
                if len(note) > 17:
                    note = note[:16] + "…"
            else:
                note = ""
            ttk.Button(
                grid,
                text=f"{ICON_LABELS[icon]}\n{note}",
                image=pins.get(icon) or "",
                compound="top",
                width=18,
                style=("IconCurrent.TButton" if icon == current else "Icon.TButton"),
                command=lambda icon=icon: self._pick(icon),
            ).grid(row=i // self.COLUMNS, column=i % self.COLUMNS, padx=3, pady=3, sticky="nsew")

        ttk.Button(frame, text="Cancel", style="Secondary.TButton", command=self.destroy).pack(
            anchor="e", pady=(14, 0)
        )
        self.bind("<Escape>", lambda _e: self.destroy())
        center_over(self, parent)
        make_modal(self)

    def _pick(self, icon: str) -> None:
        self.choice = icon
        self.destroy()


class TypeListEditor(ttk.Frame):
    """Each location type with its pin, a restock checkbox and a “Change icon…” button.

    Changes are made straight to the LocationType objects passed in (.icon and .restock).
    """

    def __init__(self, parent: tk.Misc, types: list, pins: PinImages, show_new: bool = True):
        super().__init__(parent, style="Card.TFrame")
        self.types = types
        self.pins = pins
        self.show_new = show_new
        self.widgets: dict[int, dict] = {}  # id(type) → its row's widgets

        self.gray_note = ttk.Label(self, style="Hint.TLabel", wraplength=600, justify="left")
        self._top_line = ttk.Separator(self)
        self._top_line.pack(side="top", fill="x")
        scroller = ScrollFrame(self)
        scroller.pack(fill="both", expand=True)
        for t in types:
            self._add_row(scroller.inner, t)
        self._refresh()

    def _add_row(self, parent: ttk.Frame, t) -> None:
        row = ttk.Frame(parent, style="Card.TFrame", padding=(2, 7))
        row.pack(fill="x")
        pin = ttk.Label(row, style="Body.TLabel")
        pin.pack(side="left", padx=(0, 10))

        ttk.Button(row, text="Change icon…", style="Small.TButton", command=lambda: self.change_icon(t)).pack(
            side="right", padx=(0, 4)
        )
        restock = tk.BooleanVar(value=t.restock)
        ttk.Checkbutton(
            row,
            text="Restock button",
            variable=restock,
            style="Card.TCheckbutton",
            command=lambda: setattr(t, "restock", restock.get()),
        ).pack(side="right", padx=(0, 16))

        text = ttk.Frame(row, style="Card.TFrame")
        text.pack(side="left", fill="x", expand=True)
        title = ttk.Frame(text, style="Card.TFrame")
        title.pack(anchor="w")
        ttk.Label(title, text=t.name, style="TypeName.TLabel").pack(side="left")
        if self.show_new and t.is_new:
            ttk.Label(title, text="NEW", style="New.TLabel").pack(side="left", padx=(8, 0))
        detail = ttk.Label(text, style="Hint.TLabel")
        detail.pack(anchor="w")

        ttk.Separator(parent).pack(fill="x")
        self.widgets[id(t)] = {"pin": pin, "detail": detail, "restock": restock}

    def _refresh(self) -> None:
        for t in self.types:
            w = self.widgets[id(t)]
            w["pin"].configure(image=self.pins.get(t.icon) or "")
            places = f"{t.count} location{'s' if t.count != 1 else ''}"
            icon = "Plain gray pin" if t.icon == OTHER_ICON else f"{ICON_LABELS.get(t.icon, t.icon)} icon"
            w["detail"].configure(text=f"{places}  ·  {icon}")
        gray = [t.name for t in self.types if t.icon == OTHER_ICON]
        if gray:
            self.gray_note.configure(
                text=f"There are {len(self.types)} types but 20 icons, so {len(gray)} share a plain gray pin. "
                "To give a type an icon, pick one from another type (they swap), or combine "
                "similar types in the Excel file."
            )
            self.gray_note.pack(side="top", anchor="w", pady=(0, 6), before=self._top_line)
        else:
            self.gray_note.pack_forget()

    def change_icon(self, t) -> None:
        top = self.winfo_toplevel()
        owners = {o.icon: o.name for o in self.types if o is not t and o.icon != OTHER_ICON}
        picker = IconPicker(top, t.name, t.icon, owners, self.pins)
        self.wait_window(picker)
        if isinstance(top, tk.Toplevel):
            try:
                top.grab_set()  # the picker took over this window's grab
            except tk.TclError:
                pass
        icon = picker.choice
        if not icon or icon == t.icon:
            return
        other = next((o for o in self.types if o is not t and o.icon == icon), None)
        if other is not None:
            gets = (
                "a plain gray pin (all 20 icons are in use)"
                if t.icon == OTHER_ICON
                else f"the {ICON_LABELS.get(t.icon, t.icon)} icon"
            )
            if not messagebox.askyesno(
                "Swap icons?",
                f"“{other.name}” already uses the {ICON_LABELS[icon]} icon.\n\n"
                f"Swap them? “{t.name}” gets the {ICON_LABELS[icon]} icon, and “{other.name}” gets {gets}.",
                parent=top,
            ):
                return
            other.icon = t.icon
        t.icon = icon
        self._refresh()


class LocationTypesDialog(tk.Toplevel):
    """“Location types & icons” window. After it closes, `.saved` says whether to update the map."""

    def __init__(self, parent: tk.Misc, types: list, pins: PinImages, intro: str):
        super().__init__(parent)
        self.title("Location types & icons")
        self.configure(bg="#ffffff")
        self.transient(parent)
        self.geometry("680x540")
        self.minsize(600, 400)
        self.saved = False

        frame = ttk.Frame(self, style="Card.TFrame", padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=intro, style="Body.TLabel", wraplength=630, justify="left").pack(anchor="w")
        ttk.Label(frame, text=RESTOCK_HINT, style="Hint.TLabel", wraplength=630, justify="left").pack(
            anchor="w", pady=(6, 10)
        )

        buttons = ttk.Frame(frame, style="Card.TFrame")
        buttons.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(buttons, text="Save & update map", style="Primary.TButton", command=self._save).pack(side="right")
        ttk.Button(buttons, text="Cancel", style="Secondary.TButton", command=self.destroy).pack(
            side="right", padx=(0, 8)
        )
        ttk.Label(buttons, text="Nothing changes on the map until you save.", style="Hint.TLabel").pack(side="left")

        TypeListEditor(frame, types, pins).pack(fill="both", expand=True)
        center_over(self, parent)
        make_modal(self)

    def _save(self) -> None:
        self.saved = True
        self.destroy()


class SetupWizard(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("NaloxBox Map Setup")
        self.geometry("720x580")
        self.minsize(640, 520)
        self.configure(bg="#f7f4ef")

        self.existing = load_existing_config()
        self.preview = PreviewServer(PROJECT_ROOT)
        self.mode: Optional[str] = None  # "new" | "edit"
        self.preview_opened = False
        self.saved = False
        self.save_btn: Optional[ttk.Button] = None
        self.finish_hint: Optional[ttk.Label] = None

        self.var_county = tk.StringVar(value=self.existing.get("county", ""))
        self.var_state = tk.StringVar(value=self.existing.get("state", "") or "New York")
        self.var_token = tk.StringVar(value=self.existing.get("mapboxToken", ""))
        self.var_map_title = tk.StringVar(
            value=self.existing.get("mapTitle", "") or ""
        )
        self.var_excel = tk.StringVar(
            value=str(DEFAULT_EXCEL) if DEFAULT_EXCEL.exists() else ""
        )
        self.var_feedback = tk.StringVar(value=self.existing.get("feedbackSurveyUrl", ""))
        self.var_naloxone = tk.StringVar(value=self.existing.get("naloxoneInfoUrl", ""))
        self.var_restock = tk.StringVar(value=self.existing.get("restockFormspreeUrl", ""))
        self.status_var = tk.StringVar(value="")
        self.step_index = 0
        self.pin_images = PinImages(self)
        self.type_scan = None  # Excel file as read on the Locations step (new map), with icon choices

        if has_existing_setup(self.existing):
            self.steps: list[tuple[str, Callable[[], None]]] = [
                ("Get Started", self.build_choice),
            ]
        else:
            self.mode = "new"
            self.steps = self._new_map_steps()

        self._style()
        self._build_shell()
        self.show_step(0)
        self.protocol("WM_DELETE_WINDOW", self.try_close)

    def _new_map_steps(self) -> list[tuple[str, Callable[[], None]]]:
        return [
            ("Welcome", self.build_welcome),
            ("Your County", self.build_county),
            ("Mapbox Token", self.build_token),
            ("Locations", self.build_locations),
            ("Location Types", self.build_location_types),
            ("Optional Links", self.build_links),
            ("Preview & Save", self.build_finish),
        ]

    def _edit_map_steps(self) -> list[tuple[str, Callable[[], None]]]:
        return [
            ("Edit this map", self.build_edit),
            ("Preview & Save", self.build_finish),
        ]

    def _style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#f7f4ef")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("Title.TLabel", background="#f7f4ef", font=("Helvetica", 20, "bold"), foreground="#1f2a24")
        style.configure("Subtitle.TLabel", background="#f7f4ef", font=("Helvetica", 11), foreground="#4a5750")
        style.configure("Body.TLabel", background="#ffffff", font=("Helvetica", 11), foreground="#24312b")
        style.configure("Hint.TLabel", background="#ffffff", font=("Helvetica", 10), foreground="#66756d")
        style.configure("Step.TLabel", background="#f7f4ef", font=("Helvetica", 10, "bold"), foreground="#0f766e")
        style.configure("Primary.TButton", font=("Helvetica", 11, "bold"), padding=(14, 8))
        style.configure("Secondary.TButton", font=("Helvetica", 11), padding=(12, 8))
        style.configure("Status.TLabel", background="#f7f4ef", font=("Helvetica", 10), foreground="#334155")
        # Location types list and icon picker
        style.configure("TypeName.TLabel", background="#ffffff", font=("Helvetica", 11, "bold"), foreground="#24312b")
        style.configure("New.TLabel", background="#0f766e", foreground="#ffffff", font=("Helvetica", 9, "bold"),
                        padding=(5, 1))
        style.configure("Small.TButton", font=("Helvetica", 10), padding=(8, 4))
        style.configure("Icon.TButton", font=("Helvetica", 10), padding=(4, 6))
        style.configure("IconCurrent.TButton", font=("Helvetica", 10, "bold"), padding=(4, 6), background="#ccfbf1")
        style.map("IconCurrent.TButton", background=[("active", "#99f6e4")])
        style.configure("Card.TCheckbutton", background="#ffffff", font=("Helvetica", 10), foreground="#24312b")
        style.map("Card.TCheckbutton", background=[("active", "#ffffff")])

    def _build_shell(self) -> None:
        header = ttk.Frame(self)
        header.pack(fill="x", padx=24, pady=(18, 8))
        ttk.Label(header, text="NaloxBox Map Setup", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Follow a few simple steps to get your county’s map ready.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        self.step_label = ttk.Label(header, text="", style="Step.TLabel")
        self.step_label.pack(anchor="w", pady=(10, 0))

        self.card = ttk.Frame(self, style="Card.TFrame", padding=20)
        self.card.pack(fill="both", expand=True, padx=24, pady=8)

        self.content = ttk.Frame(self.card, style="Card.TFrame")
        self.content.pack(fill="both", expand=True)

        footer = ttk.Frame(self)
        footer.pack(fill="x", padx=24, pady=(4, 16))

        self.status = ttk.Label(footer, textvariable=self.status_var, style="Status.TLabel")
        self.status.pack(side="left", fill="x", expand=True)

        nav = ttk.Frame(footer)
        nav.pack(side="right")
        self.back_btn = ttk.Button(nav, text="Back", style="Secondary.TButton", command=self.go_back)
        self.back_btn.pack(side="left", padx=(0, 8))
        self.next_btn = ttk.Button(nav, text="Continue", style="Primary.TButton", command=self.go_next)
        self.next_btn.pack(side="left")

    def clear_content(self) -> None:
        for child in self.content.winfo_children():
            child.destroy()

    def show_step(self, index: int) -> None:
        self.step_index = index
        title, builder = self.steps[index]
        self.step_label.configure(text=f"Step {index + 1} of {len(self.steps)} · {title}")
        self.clear_content()
        self.save_btn = None
        self.finish_hint = None
        builder()
        on_choice = title == "Get Started"
        self.back_btn.configure(state=("disabled" if index == 0 or on_choice else "normal"))
        if on_choice:
            self.next_btn.configure(state="disabled", text="Continue")
        elif index == len(self.steps) - 1:
            self.next_btn.configure(state="normal", text="Close")
        else:
            self.next_btn.configure(state="normal", text="Continue")
        if title != "Preview & Save":
            self.status_var.set("")

    def go_back(self) -> None:
        if self.step_index > 0:
            self.show_step(self.step_index - 1)

    def go_next(self) -> None:
        if self.steps[self.step_index][0] == "Get Started":
            return
        if self.step_index == len(self.steps) - 1:
            self.try_close()
            return
        if not self.validate_current_step():
            return
        self.show_step(self.step_index + 1)

    def try_close(self) -> None:
        if self.preview_opened and not self.saved:
            if not messagebox.askyesno(
                "Close without saving?",
                "You opened a preview but have not saved yet.\n\n"
                "Close without saving your map?",
            ):
                return
        self.on_close()

    def validate_current_step(self) -> bool:
        name = self.steps[self.step_index][0]
        if name == "Edit this map":
            problem = token_problem(self.var_token.get())
            if problem:
                messagebox.showerror("Wrong kind of Mapbox token", problem)
                return False
        if name in ("Welcome", "Edit this map"):
            return self.ensure_dependencies()
        if name == "Your County":
            county = self.var_county.get().strip()
            state = self.var_state.get().strip()
            if not county or not state:
                messagebox.showwarning("Missing info", "Please enter both a county and a state.")
                return False
            if not self.var_map_title.get().strip():
                self.var_map_title.set(f"{county} NaloxBox Map")
            return self.run_with_busy("Downloading county border…", self.fetch_border)
        if name == "Mapbox Token":
            token = self.var_token.get().strip()
            problem = token_problem(token)
            if problem:
                messagebox.showerror("Wrong kind of Mapbox token", problem)
                return False
            if not token:
                if not messagebox.askyesno(
                    "No token yet",
                    "The map needs a Mapbox token to display.\n\nContinue without one for now?",
                ):
                    return False
            return True
        if name == "Locations":
            excel = self.var_excel.get().strip()
            if not excel:
                messagebox.showwarning(
                    "Locations file needed",
                    "Please choose your Excel locations file, or skip by leaving sample data.",
                )
                return False
            if not Path(excel).exists():
                messagebox.showerror("File not found", f"Could not find:\n{excel}")
                return False
            if not self.confirm_excel_saved(Path(excel)):
                return False
            # Only read the file here; the map is written after icons are chosen on the next step
            earlier_choices = type_settings_of(self.type_scan.types) if self.type_scan else None
            scan = self.run_location_scan(Path(excel), earlier_choices)
            if scan is None:
                return False
            if scan.skipped:
                messagebox.showwarning("Some rows will be left off the map", skipped_rows_text(scan))
            self.type_scan = scan
            return True
        if name == "Location Types":
            if self.type_scan is None:
                return False
            excel = Path(self.var_excel.get().strip())
            return self.run_location_update(excel, type_settings_of(self.type_scan.types)) is not None
        return True

    def choose_new_map(self) -> None:
        if has_existing_setup(self.existing):
            county = self.existing.get("county") or "the current county"
            if not messagebox.askyesno(
                "Start a new map?",
                f"This folder already has a map for {county}.\n\n"
                "Creating a new map will replace the county border, locations, "
                "and settings when you click Save.\n\n"
                "Continue?",
            ):
                return
        self.mode = "new"
        self.preview_opened = False
        self.saved = False
        self.type_scan = None
        self.steps = self._new_map_steps()
        self.show_step(0)

    def choose_edit_map(self) -> None:
        self.mode = "edit"
        self.preview_opened = False
        self.saved = False
        # Reload latest config into the form
        self.existing = load_existing_config()
        self.var_county.set(self.existing.get("county", ""))
        self.var_state.set(self.existing.get("state", "") or "New York")
        self.var_token.set(self.existing.get("mapboxToken", ""))
        self.var_map_title.set(self.existing.get("mapTitle", ""))
        self.var_feedback.set(self.existing.get("feedbackSurveyUrl", ""))
        self.var_naloxone.set(self.existing.get("naloxoneInfoUrl", ""))
        self.var_restock.set(self.existing.get("restockFormspreeUrl", ""))
        self.steps = self._edit_map_steps()
        self.show_step(0)

    def run_task(
        self,
        title: str,
        message: str,
        work: Callable[[Callable[[str], None]], object],
        show_log: bool = False,
    ) -> tuple[bool, object]:
        """Run slow work with a progress window. Returns (ok, result-or-exception)."""
        dialog = TaskDialog(self, title, message, work, show_log)
        self.wait_window(dialog)
        if dialog.error is not None:
            return False, dialog.error
        return True, dialog.result

    def ensure_dependencies(self) -> bool:
        missing = missing_packages()
        if not missing:
            return True
        if not messagebox.askyesno(
            "Install helper tools",
            "A few free helper tools need to be installed once:\n\n"
            + ", ".join(missing)
            + "\n\nInstall them now? (internet required, takes a few minutes)",
        ):
            return False
        return self.install_helpers()

    def install_helpers(self) -> bool:
        ok, result = self.run_task(
            "Installing helper tools",
            "Installing the free helper tools the map needs.\n"
            "This can take a few minutes — please keep this window open.",
            lambda log: install_requirements(on_output=log),
            show_log=True,
        )
        if not ok:
            detail = str(result) if isinstance(result, InstallError) else f"Unexpected problem: {result}"
            messagebox.showerror("Install did not finish", detail)
            self.status_var.set("Helper tools are not installed yet.")
            return False
        if missing_packages():
            messagebox.showinfo(
                "Almost there",
                "The helper tools were installed.\n\nClose Setup Map and open it again to finish.",
            )
            return False
        self.status_var.set("Helper tools are installed.")
        return True

    def check_helper_tools(self) -> None:
        if not messagebox.askyesno(
            "Check helper tools",
            "This checks the free helper tools the map needs and installs anything missing.\n\n"
            "An internet connection is needed. Continue?",
        ):
            return
        if self.install_helpers():
            messagebox.showinfo("Helper tools ready", "All helper tools are installed and working.")
        if self.steps[self.step_index][0] == "Get Started":
            self.show_step(self.step_index)

    def confirm_excel_saved(self, excel: Path) -> bool:
        if not excel_looks_open(excel):
            return True
        return messagebox.askyesno(
            "Is the Excel file still open?",
            f"It looks like “{excel.name}” is open in Excel.\n\n"
            "Save your changes in Excel first so they are included.\n\n"
            "Update the map now?",
        )

    def show_location_error(self, exc: BaseException) -> None:
        messagebox.showerror(
            "Locations not updated",
            friendly_location_error(exc) + "\n\nThe map was not changed.",
        )

    def run_location_update(self, excel: Path, type_settings: Optional[dict] = None):
        """Read the Excel file into map pins (in the background). Returns the summary, or None on failure."""
        ok, result = self.run_task(
            "Updating map locations",
            f"Reading “{excel.name}” and updating the map pins…",
            lambda _log: self.update_locations(str(excel), type_settings),
        )
        if not ok:
            self.show_location_error(result)  # type: ignore[arg-type]
            return None
        return result

    def run_location_scan(self, excel: Path, type_settings: Optional[dict] = None):
        """Read the Excel file without changing the map. Returns the summary, or None on failure."""
        ok, result = self.run_task(
            "Reading locations",
            f"Reading “{excel.name}”…",
            lambda _log: self.update_locations(str(excel), type_settings, dry_run=True),
        )
        if not ok:
            self.show_location_error(result)  # type: ignore[arg-type]
            return None
        return result

    def review_location_types(self, summary, new_only: bool) -> bool:
        """Show the “Location types & icons” window. True if the user clicked Save."""
        types = summary.types
        if new_only:
            new = summary.new_types
            intro = (
                f"Your Excel file has {len(new)} new location type{'s' if len(new) != 1 else ''}: "
                + ", ".join(f"“{name}”" for name in new)
                + ".\nCheck the icon and restock button for the types marked NEW, then click Save & update map."
            )
            types = sorted(types, key=lambda t: not t.is_new)  # new ones first; the map keeps Excel’s order
        else:
            intro = (
                "These are the location types in your Excel file. Change any icon or restock button, "
                "then click Save & update map."
            )
        dialog = LocationTypesDialog(self, types, self.pin_images, intro)
        self.wait_window(dialog)
        return dialog.saved

    def update_map_locations(self, review_types: bool = False) -> None:
        """One click: read the Excel file and refresh the pins on the map.

        Location types not on the map before (or all of them, with review_types) are shown
        first so an icon and restock button can be chosen for them.
        """
        if not self.ensure_dependencies():
            return
        excel = self._locations_excel()
        if excel is None or not self.confirm_excel_saved(excel):
            return

        before = count_map_pins()

        def work(_log):
            scan = self.update_locations(str(excel), dry_run=True)
            if review_types or scan.new_types:
                return scan, False  # ask about the types before writing anything
            return self.update_locations(str(excel)), True

        ok, result = self.run_task("Updating map locations", f"Reading “{excel.name}”…", work)
        if not ok:
            self.show_location_error(result)  # type: ignore[arg-type]
            return
        summary, written = result  # type: ignore[misc]
        if not written:
            if not self.review_location_types(summary, new_only=not review_types):
                self.status_var.set("Nothing was changed on the map.")
                return
            summary = self.run_location_update(excel, type_settings_of(summary.types))
            if summary is None:
                return
        self.show_step(self.step_index)  # refresh the location count on screen

        message = f"The map now has {summary.written} location{'s' if summary.written != 1 else ''}"
        message += f" (it had {before} before)." if before is not None else "."
        message += "\n\n" + location_types_text(summary)
        if summary.skipped:
            message += "\n\n" + skipped_rows_text(summary)
        message += (
            "\n\nThis updated the map on this computer. To update the public website, "
            f"upload “{project_path(LOCATIONS_GEOJSON)}” to your GitHub repository (or push this folder)."
            "\n\nOpen a preview of the map now?"
        )
        if messagebox.askyesno(
            "Map locations updated",
            message,
            icon=("warning" if summary.skipped or summary.types_sharing_gray_pin else "info"),
        ):
            self.open_preview_only()

    def _locations_excel(self) -> Optional[Path]:
        current = self.var_excel.get().strip()
        if current and Path(current).exists():
            return Path(current)
        messagebox.showinfo(
            "Choose your locations file",
            "Could not find your locations Excel file in this folder.\n\nPlease choose it in the next window.",
        )
        self.browse_excel()
        chosen = self.var_excel.get().strip()
        return Path(chosen) if chosen and Path(chosen).exists() else None

    def fetch_border(self) -> None:
        from CountyBorderUpdater import fetch_county_geojson, write_geojson

        county = self.var_county.get().strip()
        state = self.var_state.get().strip()
        fc = fetch_county_geojson(county, state)
        write_geojson(BORDER_PATH, fc)

    def update_locations(
        self,
        excel_path: Optional[str] = None,
        type_settings: Optional[dict] = None,
        dry_run: bool = False,
    ):
        # Usually called from a background thread, so it gets the path passed in
        # rather than reading the Tk variable there.
        from AutoGeo import update_geojson_from_excel

        return update_geojson_from_excel(
            excel_path=excel_path or self.var_excel.get().strip(),
            output_geojson_path=str(LOCATIONS_GEOJSON),
            properties_columns=["name", "address", "narcanlocation", "hours", "location_type"],
            lat_col="latitude",
            lon_col="longitude",
            default_location_type="Naloxbox",
            type_settings=type_settings,
            dry_run=dry_run,
        )

    def run_with_busy(self, message: str, work: Callable[[], None]) -> bool:
        self.status_var.set(message)
        self.next_btn.configure(state="disabled")
        self.back_btn.configure(state="disabled")
        self.update_idletasks()
        ok = False
        try:
            work()
            ok = True
            self.status_var.set("Done.")
        except Exception as exc:
            messagebox.showerror("Something went wrong", str(exc))
            self.status_var.set("Please try again.")
        finally:
            self.next_btn.configure(state="normal")
            self.back_btn.configure(state=("disabled" if self.step_index == 0 else "normal"))
        return ok

    # ----- Step UIs -----

    def build_choice(self) -> None:
        county = self.existing.get("county") or "Unknown county"
        state = self.existing.get("state") or ""
        current = f"Current map: {county}" + (f", {state}" if state else "")
        pins = count_map_pins()
        if pins is not None:
            current += f"   ·   {pins} location{'s' if pins != 1 else ''} on the map"
        ttk.Label(
            self.content,
            text="This folder already has a map set up.",
            style="Body.TLabel",
        ).pack(anchor="w")
        ttk.Label(self.content, text=current, style="Hint.TLabel").pack(anchor="w", pady=(6, 14))

        ttk.Label(self.content, text="What would you like to do?", style="Body.TLabel").pack(anchor="w")

        actions = ttk.Frame(self.content, style="Card.TFrame")
        actions.pack(anchor="w", pady=(10, 0), fill="x")

        self._choice_action(
            actions,
            "Update map locations",
            self.update_map_locations,
            "Primary.TButton",
            "Changed the Excel file? Click here to put new, edited, or removed locations on the map. "
            "“Location types & icons” changes each type’s icon and restock button.",
            extras=[
                ("Open Excel file", self.open_locations_excel),
                ("Location types & icons", lambda: self.update_map_locations(review_types=True)),
            ],
        )
        self._choice_action(
            actions,
            "Edit this map",
            self.choose_edit_map,
            "Secondary.TButton",
            "Keep the current county and pins. Update links, title, or Mapbox token only.",
        )
        self._choice_action(
            actions,
            "Make a new map",
            self.choose_new_map,
            "Secondary.TButton",
            "Choose a different county / locations. Saving will replace the current map files.",
        )

        tools = ttk.Frame(self.content, style="Card.TFrame")
        tools.pack(side="bottom", fill="x")
        ttk.Separator(tools).pack(fill="x", pady=(0, 10))
        missing = missing_packages()
        ttk.Button(
            tools,
            text="Check / install helper tools",
            style="Secondary.TButton",
            command=self.check_helper_tools,
        ).pack(side="left")
        ttk.Label(
            tools,
            text=("Missing: " + ", ".join(missing)) if missing else "All helper tools are installed.",
            style="Hint.TLabel",
        ).pack(side="left", padx=(10, 0))

    def _choice_action(
        self,
        parent: ttk.Frame,
        text: str,
        command: Callable[[], None],
        style: str,
        hint: str,
        extras: Optional[list[tuple[str, Callable[[], None]]]] = None,
    ) -> None:
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(anchor="w", fill="x")
        ttk.Button(row, text=text, style=style, command=command).pack(side="left")
        for label, action in extras or []:
            ttk.Button(row, text=label, style="Secondary.TButton", command=action).pack(side="left", padx=(8, 0))
        ttk.Label(parent, text=hint, style="Hint.TLabel", wraplength=620).pack(anchor="w", pady=(6, 12))

    def build_welcome(self) -> None:
        ttk.Label(
            self.content,
            text="Welcome! This wizard sets up your county’s NaloxBox map.",
            style="Body.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            self.content,
            text="You’ll need:",
            style="Body.TLabel",
        ).pack(anchor="w", pady=(14, 4))

        needs = [
            "A free Mapbox account (we’ll open the signup page for you)",
            "Your county name and state",
            "An Excel file of NaloxBox locations (a sample file is included)",
        ]
        for item in needs:
            ttk.Label(self.content, text=f"•  {item}", style="Hint.TLabel").pack(anchor="w", pady=2)

        ttk.Label(
            self.content,
            text="Most counties finish setup in under 10 minutes.",
            style="Hint.TLabel",
        ).pack(anchor="w", pady=(16, 0))

        missing = missing_packages()
        if missing:
            ttk.Label(
                self.content,
                text=f"First launch will install: {', '.join(missing)}",
                style="Hint.TLabel",
            ).pack(anchor="w", pady=(12, 0))
        else:
            ttk.Label(self.content, text="All helper tools are already installed.", style="Hint.TLabel").pack(
                anchor="w", pady=(12, 0)
            )

    def build_edit(self) -> None:
        county = self.var_county.get().strip() or "—"
        state = self.var_state.get().strip() or "—"
        ttk.Label(
            self.content,
            text=f"Editing: {county}, {state}",
            style="Body.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            self.content,
            text="County border and location pins stay as they are. Change only what you need below.",
            style="Hint.TLabel",
            wraplength=620,
        ).pack(anchor="w", pady=(4, 12))

        ttk.Label(self.content, text="Map title", style="Body.TLabel").pack(anchor="w")
        ttk.Entry(self.content, textvariable=self.var_map_title).pack(fill="x", pady=(4, 10))

        ttk.Label(self.content, text="Mapbox public access token", style="Body.TLabel").pack(anchor="w")
        ttk.Entry(self.content, textvariable=self.var_token).pack(fill="x", pady=(4, 2))
        if token_stays_local():
            ttk.Label(
                self.content,
                text="Kept on this computer only (config.local.js). The published map has no token.",
                style="Hint.TLabel",
            ).pack(anchor="w")
        ttk.Frame(self.content, style="Card.TFrame", height=8).pack()

        self._labeled_entry("Feedback survey URL", self.var_feedback, "https://forms.office.com/…")
        self._labeled_entry("Learn more about Naloxone URL", self.var_naloxone, "https://yourcounty.gov/…")
        self._labeled_entry(
            "Formspree restock form URL (optional)",
            self.var_restock,
            "https://formspree.io/f/…",
        )

    def build_county(self) -> None:
        ttk.Label(self.content, text="Where is this map for?", style="Body.TLabel").pack(anchor="w")
        ttk.Label(
            self.content,
            text="We use this to draw your county border and title the map.",
            style="Hint.TLabel",
        ).pack(anchor="w", pady=(4, 12))

        ttk.Label(self.content, text="State", style="Body.TLabel").pack(anchor="w")
        state_box = ttk.Combobox(self.content, textvariable=self.var_state, values=US_STATES, state="readonly")
        state_box.pack(fill="x", pady=(4, 10))

        ttk.Label(self.content, text="County", style="Body.TLabel").pack(anchor="w", pady=(4, 0))
        self.county_box = ttk.Combobox(
            self.content,
            textvariable=self.var_county,
            values=NY_COUNTIES,
            state="readonly",
        )
        self.county_box.pack(fill="x", pady=(4, 4))
        self.county_hint = ttk.Label(
            self.content,
            text="Choose from all 62 New York counties.",
            style="Hint.TLabel",
        )
        self.county_hint.pack(anchor="w")

        # Keep county list in sync with the selected state
        state_box.bind("<<ComboboxSelected>>", self._on_state_changed)
        self._on_state_changed()

        ttk.Label(self.content, text="Map title (optional)", style="Body.TLabel").pack(anchor="w", pady=(14, 0))
        ttk.Entry(self.content, textvariable=self.var_map_title).pack(fill="x", pady=(4, 4))
        ttk.Label(
            self.content,
            text="Leave blank to use “Your County NaloxBox Map”.",
            style="Hint.TLabel",
        ).pack(anchor="w")

    def _on_state_changed(self, _event=None) -> None:
        if not hasattr(self, "county_box"):
            return
        state = self.var_state.get().strip()
        if state == "New York":
            self.county_box.configure(values=NY_COUNTIES, state="readonly")
            self.county_hint.configure(text="Choose from all 62 New York counties.")
            current = self.var_county.get().strip()
            if current and current not in NY_COUNTIES:
                # Try normalizing "Sullivan" -> "Sullivan County"
                match = next(
                    (c for c in NY_COUNTIES if c.lower() == current.lower()
                     or c.lower() == f"{current} county".lower()
                     or c.lower().startswith(current.lower())),
                    "",
                )
                self.var_county.set(match)
        else:
            self.county_box.configure(values=(), state="normal")
            self.county_hint.configure(
                text='Type the county name, e.g. "Orange County".'
            )

    def build_token(self) -> None:
        ttk.Label(self.content, text="Connect Mapbox (free)", style="Body.TLabel").pack(anchor="w")
        ttk.Label(
            self.content,
            text="Mapbox powers the map. Create a free account, copy your public token, and paste it below.",
            style="Hint.TLabel",
            wraplength=620,
        ).pack(anchor="w", pady=(4, 12))

        btn_row = ttk.Frame(self.content, style="Card.TFrame")
        btn_row.pack(anchor="w", pady=(0, 12))
        ttk.Button(
            btn_row,
            text="Open Mapbox signup",
            style="Secondary.TButton",
            command=lambda: webbrowser.open("https://account.mapbox.com/auth/signup/"),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            btn_row,
            text="Open access tokens",
            style="Secondary.TButton",
            command=lambda: webbrowser.open("https://console.mapbox.com/account/access-tokens/"),
        ).pack(side="left")

        ttk.Label(self.content, text="Paste your public access token", style="Body.TLabel").pack(anchor="w")
        ttk.Entry(self.content, textvariable=self.var_token).pack(fill="x", pady=(4, 6))
        self._token_hint()

    def _token_hint(self) -> None:
        if token_stays_local():
            text = (
                "This computer keeps the token in config.local.js, which is never uploaded, so only "
                "previews on this computer can use it. The published map stays without a token."
            )
        else:
            text = (
                "It starts with pk. This kind of token is meant to be public: anyone who opens your "
                "published map can see it. To stop other websites from using it, add your map’s web "
                "address as a URL restriction on the Mapbox Access tokens page."
            )
        ttk.Label(self.content, text=text, style="Hint.TLabel", wraplength=620, justify="left").pack(anchor="w")

    def build_locations(self) -> None:
        ttk.Label(self.content, text="Add your NaloxBox locations", style="Body.TLabel").pack(anchor="w")
        ttk.Label(
            self.content,
            text="Use the Excel template. Fill in name, address, hours, latitude, and longitude for each site.",
            style="Hint.TLabel",
            wraplength=620,
        ).pack(anchor="w", pady=(4, 12))

        row = ttk.Frame(self.content, style="Card.TFrame")
        row.pack(fill="x")
        ttk.Entry(row, textvariable=self.var_excel).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Browse…", style="Secondary.TButton", command=self.browse_excel).pack(
            side="left", padx=(8, 0)
        )

        actions = ttk.Frame(self.content, style="Card.TFrame")
        actions.pack(anchor="w", pady=(12, 0))
        ttk.Button(
            actions,
            text="Open Excel template",
            style="Secondary.TButton",
            command=self.open_excel_template,
        ).pack(side="left", padx=(0, 8))

        ttk.Label(
            self.content,
            text="Required columns: address, name, narcanlocation, hours, longitude, latitude, location_type",
            style="Hint.TLabel",
            wraplength=620,
        ).pack(anchor="w", pady=(14, 0))
        ttk.Label(
            self.content,
            text="location_type can be anything (Naloxbox, Pharmacy, Library…). On the next step you "
            "choose an icon for each type (up to 20) and which types get a restock button.",
            style="Hint.TLabel",
            wraplength=620,
        ).pack(anchor="w", pady=(6, 0))

    def build_location_types(self) -> None:
        ttk.Label(self.content, text="Choose an icon for each location type", style="Body.TLabel").pack(anchor="w")
        if self.type_scan is None:
            ttk.Label(self.content, text="Go back and choose your Excel file first.", style="Hint.TLabel").pack(
                anchor="w", pady=(4, 0)
            )
            return
        count = len(self.type_scan.types)
        ttk.Label(
            self.content,
            text=f"Your Excel file has {count} location type{'s' if count != 1 else ''}. "
            "Each gets its own pin and a line in the map legend. " + RESTOCK_HINT,
            style="Hint.TLabel",
            wraplength=620,
            justify="left",
        ).pack(anchor="w", pady=(4, 10))
        TypeListEditor(self.content, self.type_scan.types, self.pin_images, show_new=False).pack(
            fill="both", expand=True
        )

    def build_links(self) -> None:
        ttk.Label(self.content, text="Optional links (you can skip these)", style="Body.TLabel").pack(anchor="w")
        ttk.Label(
            self.content,
            text="These appear in the Information / Narcan panels and for restock alerts.",
            style="Hint.TLabel",
            wraplength=620,
        ).pack(anchor="w", pady=(4, 12))

        self._labeled_entry("Feedback survey URL", self.var_feedback, "https://forms.office.com/…")
        self._labeled_entry("Learn more about Naloxone URL", self.var_naloxone, "https://yourcounty.gov/…")
        self._labeled_entry(
            "Formspree restock form URL (optional)",
            self.var_restock,
            "https://formspree.io/f/…",
        )
        ttk.Label(
            self.content,
            text="Leave blank to keep the template defaults or hide later.",
            style="Hint.TLabel",
        ).pack(anchor="w", pady=(8, 0))

    def build_finish(self) -> None:
        mode_label = "new map" if self.mode == "new" else "edits"
        ttk.Label(
            self.content,
            text="Preview your map, then Save to make it official.",
            style="Body.TLabel",
        ).pack(anchor="w")
        summary = (
            f"County: {self.var_county.get().strip() or '—'}\n"
            f"State: {self.var_state.get().strip() or '—'}\n"
            f"Mode: {mode_label}\n"
            f"Mapbox token: {'set' if self.var_token.get().strip() else 'not set'}"
        )
        ttk.Label(self.content, text=summary, style="Hint.TLabel", justify="left").pack(anchor="w", pady=(10, 14))

        actions = ttk.Frame(self.content, style="Card.TFrame")
        actions.pack(anchor="w")

        ttk.Button(
            actions,
            text="1. Open map preview",
            style="Primary.TButton",
            command=self.open_preview,
        ).pack(side="left", padx=(0, 8))

        self.save_btn = ttk.Button(
            actions,
            text="2. Save map",
            style="Secondary.TButton",
            command=self.save_everything,
        )
        self.save_btn.pack(side="left")
        # Save stays available while the preview browser is still open
        self.save_btn.configure(state=("normal" if self.preview_opened else "disabled"))

        self.finish_hint = ttk.Label(
            self.content,
            text="",
            style="Hint.TLabel",
            justify="left",
            wraplength=620,
        )
        self.finish_hint.pack(anchor="w", pady=(16, 0))
        self._refresh_finish_hint()

        if self.saved:
            publish = ttk.Frame(self.content, style="Card.TFrame")
            publish.pack(anchor="w", fill="x", pady=(16, 0))
            ttk.Label(
                publish,
                text="Next: make it public",
                style="Body.TLabel",
            ).pack(anchor="w")
            ttk.Label(
                publish,
                text="Your files are overwritten and ready. Push this folder to GitHub, "
                "then turn on GitHub Pages so the public can open your map.",
                style="Hint.TLabel",
                wraplength=620,
            ).pack(anchor="w", pady=(4, 8))
            ttk.Button(
                publish,
                text="Open GitHub Pages help",
                style="Secondary.TButton",
                command=lambda: webbrowser.open(
                    "https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site"
                ),
            ).pack(anchor="w")

    def _refresh_finish_hint(self) -> None:
        if not self.finish_hint:
            return
        if self.saved:
            self.finish_hint.configure(
                text="Saved. You can keep the preview open, or click Close when you’re done.\n"
                "Then push to GitHub and enable Pages to publish."
            )
        elif self.preview_opened:
            self.finish_hint.configure(
                text="Preview is open in your browser. Check the border and pins, "
                "then click Save map — that overwrites this folder with your county’s setup."
            )
        else:
            self.finish_hint.configure(
                text="Open the preview first (leave that browser tab open). "
                "Save becomes available so you can confirm before closing."
            )

    def _labeled_entry(self, label: str, variable: tk.StringVar, placeholder_hint: str) -> None:
        ttk.Label(self.content, text=label, style="Body.TLabel").pack(anchor="w", pady=(8, 0))
        ttk.Entry(self.content, textvariable=variable).pack(fill="x", pady=(4, 2))
        ttk.Label(self.content, text=placeholder_hint, style="Hint.TLabel").pack(anchor="w")

    def browse_excel(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose locations Excel file",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")],
            initialdir=str(PROJECT_ROOT),
        )
        if path:
            self.var_excel.set(path)

    def open_excel_template(self) -> None:
        target = DEFAULT_EXCEL if DEFAULT_EXCEL.exists() else None
        if not target:
            messagebox.showinfo(
                "Template missing",
                "Place an Excel file named “Locations File for Naloxbox.xlsx” in this folder.",
            )
            return
        self._open_file(target)

    def open_locations_excel(self) -> None:
        current = self.var_excel.get().strip()
        if current and Path(current).exists():
            self._open_file(Path(current))
        else:
            self.open_excel_template()

    def _open_file(self, target: Path) -> None:
        try:
            if sys.platform == "darwin":
                subprocess.call(["open", str(target)])
            elif os.name == "nt":
                os.startfile(str(target))  # type: ignore[attr-defined]
            else:
                subprocess.call(["xdg-open", str(target)])
        except Exception as exc:
            messagebox.showerror("Could not open file", str(exc))

    def save_everything(self) -> None:
        if not self.preview_opened:
            messagebox.showinfo(
                "Preview first",
                "Open the map preview first, check that it looks right, then Save.",
            )
            return

        county = self.var_county.get().strip()
        state = self.var_state.get().strip()
        if not county or not state:
            messagebox.showwarning("Missing info", "County and state are required.")
            return

        if self.mode == "new" and has_existing_setup(self.existing):
            if not messagebox.askyesno(
                "Overwrite current map?",
                "Saving will overwrite this folder’s map files with your new setup.\n\n"
                "Continue?",
            ):
                return

        def work() -> None:
            if self.mode == "new":
                if not BORDER_PATH.exists():
                    self.fetch_border()
                excel = self.var_excel.get().strip()
                if excel and Path(excel).exists():
                    self.update_locations(
                        excel, type_settings_of(self.type_scan.types) if self.type_scan else None
                    )
            write_config_js(
                token=self.var_token.get(),
                county=county,
                state=state,
                map_title=self.var_map_title.get(),
                feedback=self.var_feedback.get(),
                naloxone=self.var_naloxone.get(),
                restock=self.var_restock.get(),
            )

        if self.run_with_busy("Saving your map…", work):
            self.saved = True
            self.existing = load_existing_config()
            # Keep preview running; refresh finish panel with publish steps
            if self.steps[self.step_index][0] == "Preview & Save":
                self.show_step(self.step_index)
            messagebox.showinfo(
                "Saved",
                "Your map files are updated.\n\n"
                f"• {project_path(CONFIG_PATH)}\n"
                + (
                    f"• {project_path(LOCAL_CONFIG_PATH)} (your token, stays on this computer)\n"
                    if token_stays_local()
                    else ""
                )
                + (
                    f"• {project_path(BORDER_PATH)}\n• {project_path(LOCATIONS_GEOJSON)}\n\n"
                    if self.mode == "new"
                    else "\n"
                )
                + "Keep the preview open if you want. When you’re ready, push to GitHub "
                "and turn on GitHub Pages to make it public.",
            )

    def open_preview(self) -> None:
        try:
            # Write current form values so the preview reflects what they’ll save
            if self.var_county.get().strip() and self.var_state.get().strip():
                write_config_js(
                    token=self.var_token.get(),
                    county=self.var_county.get(),
                    state=self.var_state.get(),
                    map_title=self.var_map_title.get(),
                    feedback=self.var_feedback.get(),
                    naloxone=self.var_naloxone.get(),
                    restock=self.var_restock.get(),
                )
            url = self.preview.start()
            webbrowser.open(url)
            self.preview_opened = True
            if self.save_btn is not None:
                self.save_btn.configure(state="normal")
            self._refresh_finish_hint()
            self.status_var.set(f"Preview open — Save is available. {url}")
        except Exception as exc:
            local = PROJECT_ROOT / "index.html"
            webbrowser.open(local.as_uri())
            self.preview_opened = True
            if self.save_btn is not None:
                self.save_btn.configure(state="normal")
            self._refresh_finish_hint()
            self.status_var.set(f"Opened local file (server issue: {exc})")

    def open_preview_only(self) -> None:
        """Show the map as it is now, without changing any settings."""
        try:
            url = self.preview.start()
        except Exception:
            url = (PROJECT_ROOT / "index.html").as_uri()
        webbrowser.open(url)
        self.status_var.set(f"Preview open in your browser: {url}")

    def on_close(self) -> None:
        self.preview.stop()
        self.destroy()


def main() -> None:
    # Ensure we run from the project folder so relative assets resolve
    os.chdir(PROJECT_ROOT)
    app = SetupWizard()
    app.mainloop()


if __name__ == "__main__":
    main()
