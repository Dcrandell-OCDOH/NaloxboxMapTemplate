import geojson
import tkinter as tk
from tkinter import messagebox
from tkinter import filedialog
import requests


def fetch_county_geojson(county_name, state_name, country_name="USA"):
    """Fetch a county boundary polygon from OpenStreetMap via Nominatim; returns FeatureCollection."""
    user_agent = "NaloxBoxMap/1.0 (contact: example@example.com)"
    session = requests.Session()
    session.headers.update({"User-Agent": user_agent})

    query = f"{county_name}, {state_name}, {country_name}"
    params = {
        "q": query,
        "format": "json",
        "addressdetails": 1,
        "limit": 1,
        "polygon_geojson": 1,
    }
    nominatim_url = "https://nominatim.openstreetmap.org/search"
    r = session.get(nominatim_url, params=params, timeout=25)
    r.raise_for_status()
    results = r.json()
    if not results or not results[0].get("geojson"):
        raise ValueError("Could not obtain county polygon. Try a different name or try again later.")

    geometry = results[0]["geojson"]
    feature = geojson.Feature(geometry=geometry, properties={"name": query, "source": "nominatim"})
    return geojson.FeatureCollection([feature])


def write_geojson(file_path, feature_collection):
    with open(file_path, "w", encoding="utf-8") as f:
        geojson.dump(feature_collection, f)


def on_update_border(output_path_var, county_entry, state_entry):
    county = county_entry.get().strip()
    state = state_entry.get().strip()
    if not county or not state:
        messagebox.showerror("Missing info", "Please enter both County and State.")
        return
    try:
        fc = fetch_county_geojson(county, state)
        out_path = output_path_var.get().strip() or "CountyBorder.geojson"
        write_geojson(out_path, fc)
        messagebox.showinfo("Success", f"Updated county border saved to:\n{out_path}")
    except Exception as e:
        messagebox.showerror("Failed", str(e))


def choose_output_file(output_path_var):
    fp = filedialog.asksaveasfilename(
        title="Save County Border GeoJSON",
        defaultextension=".geojson",
        filetypes=(("GeoJSON", "*.geojson"), ("JSON", "*.json"), ("All files", "*.*")),
        initialfile="CountyBorder.geojson",
    )
    if fp:
        output_path_var.set(fp)


def main():
    root = tk.Tk()
    root.title("NaloxBox Map – County Border Updater")
    root.geometry("420x200")

    tk.Label(root, text="County (e.g., Orange County)").pack(anchor="w", padx=10, pady=(10, 0))
    county_entry = tk.Entry(root)
    county_entry.pack(fill="x", padx=10)

    tk.Label(root, text="State (e.g., New York)").pack(anchor="w", padx=10, pady=(8, 0))
    state_entry = tk.Entry(root)
    state_entry.pack(fill="x", padx=10)

    output_path_var = tk.StringVar(value="CountyBorder.geojson")
    tk.Label(root, text="Output file").pack(anchor="w", padx=10, pady=(8, 0))
    output_row = tk.Frame(root)
    output_row.pack(fill="x", padx=10)
    output_entry = tk.Entry(output_row, textvariable=output_path_var)
    output_entry.pack(side="left", fill="x", expand=True)
    tk.Button(output_row, text="Browse", command=lambda: choose_output_file(output_path_var)).pack(side="left", padx=(8, 0))

    tk.Button(
        root,
        text="Update Border",
        command=lambda: on_update_border(output_path_var, county_entry, state_entry),
    ).pack(pady=12)

    root.mainloop()


if __name__ == "__main__":
    main()


