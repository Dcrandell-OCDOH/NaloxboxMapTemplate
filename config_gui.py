import tkinter as tk
from tkinter import messagebox
from tkinter import filedialog
from pathlib import Path

# Reuse updater functions
from CountyBorderUpdater import fetch_county_geojson, write_geojson


CONFIG_JS_TEMPLATE = """// Configuration written by config_gui.py
window.APP_CONFIG = {{
  mapboxToken: "{token}",
  county: "{county}",
  state: "{state}"
}};
"""


def write_config_js(path: Path, token: str, county: str, state: str) -> None:
    content = CONFIG_JS_TEMPLATE.format(
        token=(token or "").strip(),
        county=(county or "").strip(),
        state=(state or "").strip(),
    )
    path.write_text(content, encoding="utf-8")


def on_save_and_update(config_path_var, county_entry, state_entry, token_entry, border_output_var):
    token = token_entry.get().strip()
    county = county_entry.get().strip()
    state = state_entry.get().strip()
    if not token:
        if not messagebox.askyesno("No token entered", "No Mapbox token entered. Continue anyway?"):
            return
    try:
        # Write config.js
        write_config_js(Path(config_path_var.get()), token, county, state)

        # Update CountyBorder.geojson
        if county and state:
            fc = fetch_county_geojson(county, state)
            out_path = Path(border_output_var.get().strip() or "CountyBorder.geojson")
            write_geojson(out_path, fc)
        messagebox.showinfo("Success", "Configuration saved and county border updated.")
    except Exception as e:
        messagebox.showerror("Failed", str(e))


def browse_config_file(config_path_var):
    fp = filedialog.asksaveasfilename(
        title="Save config.js",
        defaultextension=".js",
        filetypes=(("JavaScript", "*.js"), ("All files", "*.*")),
        initialfile="config.js",
    )
    if fp:
        config_path_var.set(fp)


def browse_border_file(border_output_var):
    fp = filedialog.asksaveasfilename(
        title="Save County Border GeoJSON",
        defaultextension=".geojson",
        filetypes=(("GeoJSON", "*.geojson"), ("JSON", "*.json"), ("All files", "*.*")),
        initialfile="CountyBorder.geojson",
    )
    if fp:
        border_output_var.set(fp)


def main():
    root = tk.Tk()
    root.title("NaloxBox Map – Configuration")
    root.geometry("520x320")

    # Mapbox token
    tk.Label(root, text="Mapbox public access token").pack(anchor="w", padx=10, pady=(10, 0))
    token_entry = tk.Entry(root)
    token_entry.pack(fill="x", padx=10)

    # County
    tk.Label(root, text="County (e.g., Orange County)").pack(anchor="w", padx=10, pady=(8, 0))
    county_entry = tk.Entry(root)
    county_entry.pack(fill="x", padx=10)

    # State
    tk.Label(root, text="State (e.g., New York)").pack(anchor="w", padx=10, pady=(8, 0))
    state_entry = tk.Entry(root)
    state_entry.pack(fill="x", padx=10)

    # Paths
    config_path_var = tk.StringVar(value=str(Path("config.js").resolve()))
    tk.Label(root, text="Config file (config.js)").pack(anchor="w", padx=10, pady=(10, 0))
    cfg_row = tk.Frame(root)
    cfg_row.pack(fill="x", padx=10)
    tk.Entry(cfg_row, textvariable=config_path_var).pack(side="left", fill="x", expand=True)
    tk.Button(cfg_row, text="Browse", command=lambda: browse_config_file(config_path_var)).pack(side="left", padx=(8, 0))

    border_output_var = tk.StringVar(value=str(Path("CountyBorder.geojson").resolve()))
    tk.Label(root, text="County border output (CountyBorder.geojson)").pack(anchor="w", padx=10, pady=(8, 0))
    b_row = tk.Frame(root)
    b_row.pack(fill="x", padx=10)
    tk.Entry(b_row, textvariable=border_output_var).pack(side="left", fill="x", expand=True)
    tk.Button(b_row, text="Browse", command=lambda: browse_border_file(border_output_var)).pack(side="left", padx=(8, 0))

    tk.Button(
        root,
        text="Save config.js and Update Border",
        command=lambda: on_save_and_update(config_path_var, county_entry, state_entry, token_entry, border_output_var),
    ).pack(pady=14)

    root.mainloop()


if __name__ == "__main__":
    main()


