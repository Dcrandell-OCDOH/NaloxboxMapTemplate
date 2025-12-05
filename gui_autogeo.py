import os
import tkinter as tk
from tkinter import filedialog, messagebox

try:
    from AutoGeo import update_geojson_from_excel
except Exception:
    update_geojson_from_excel = None


class AutoGeoGUI:
    def __init__(self, master: tk.Tk):
        self.master = master
        self.master.title("NaloxBox GeoJSON Updater")
        self.master.geometry("620x220")

        # Resolved project paths
        self.project_root = os.path.dirname(os.path.abspath(__file__))
        self.default_output_geojson = os.path.join(self.project_root, "Extended_GeoJSON_Locations.geojson")

        # Default parameters (should match AutoGeo.py expectations)
        self.properties_columns = ['name', 'address', 'narcanlocation', 'hours', 'location_type']
        self.lat_col = 'latitude'
        self.lon_col = 'longitude'

        # UI Elements
        excel_frame = tk.Frame(self.master)
        excel_frame.pack(fill=tk.X, padx=12, pady=(12, 6))

        tk_label_excel = tk.Label(excel_frame, text="Updated Locations Excel:")
        tk_label_excel.pack(side=tk.LEFT)

        self.var_excel_path = tk.StringVar()
        entry_excel = tk.Entry(excel_frame, textvariable=self.var_excel_path)
        entry_excel.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 8))

        btn_browse_excel = tk.Button(excel_frame, text="Browse…", command=self.browse_excel)
        btn_browse_excel.pack(side=tk.LEFT)

        out_frame = tk.Frame(self.master)
        out_frame.pack(fill=tk.X, padx=12, pady=6)

        lbl_out = tk.Label(out_frame, text="Output GeoJSON:")
        lbl_out.pack(side=tk.LEFT)

        self.var_output_path = tk.StringVar(value=self.default_output_geojson)
        entry_out = tk.Entry(out_frame, textvariable=self.var_output_path)
        entry_out.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 8))

        btn_browse_out = tk.Button(out_frame, text="Change…", command=self.browse_output)
        btn_browse_out.pack(side=tk.LEFT)

        default_frame = tk.Frame(self.master)
        default_frame.pack(fill=tk.X, padx=12, pady=6)

        lbl_default_type = tk.Label(default_frame, text="Default location_type (if missing):")
        lbl_default_type.pack(side=tk.LEFT)

        self.var_default_type = tk.StringVar(value="Naloxbox")
        entry_default_type = tk.Entry(default_frame, textvariable=self.var_default_type, width=20)
        entry_default_type.pack(side=tk.LEFT, padx=(8, 0))

        btn_frame = tk.Frame(self.master)
        btn_frame.pack(fill=tk.X, padx=12, pady=(12, 6))

        self.btn_run = tk.Button(btn_frame, text="Update GeoJSON", command=self.run_update)
        self.btn_run.pack(side=tk.LEFT)

        self.status_var = tk.StringVar(value="Ready.")
        status_label = tk.Label(self.master, textvariable=self.status_var, anchor="w")
        status_label.pack(fill=tk.X, padx=12, pady=(6, 12))

        if update_geojson_from_excel is None:
            self.disable_with_error("Failed to import AutoGeo.update_geojson_from_excel. Ensure dependencies are installed and file is present.")

    def disable_with_error(self, message: str) -> None:
        self.btn_run.config(state=tk.DISABLED)
        self.status_var.set(message)

    def browse_excel(self) -> None:
        filetypes = [("Excel files", "*.xlsx;*.xls"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title="Select updated Locations Excel", filetypes=filetypes)
        if path:
            self.var_excel_path.set(path)

    def browse_output(self) -> None:
        filetypes = [("GeoJSON", "*.geojson"), ("JSON", "*.json"), ("All files", "*.*")]
        path = filedialog.asksaveasfilename(title="Select output GeoJSON", defaultextension=".geojson", filetypes=filetypes, initialfile=os.path.basename(self.default_output_geojson), initialdir=os.path.dirname(self.default_output_geojson))
        if path:
            self.var_output_path.set(path)

    def run_update(self) -> None:
        if update_geojson_from_excel is None:
            messagebox.showerror("Import Error", "Could not load update_geojson_from_excel from AutoGeo.py")
            return

        excel_path = self.var_excel_path.get().strip()
        output_path = self.var_output_path.get().strip()
        default_type = self.var_default_type.get().strip() or None

        if not excel_path:
            messagebox.showwarning("Missing file", "Please select the updated Excel file.")
            return
        if not os.path.exists(excel_path):
            messagebox.showerror("Not found", f"Excel file not found:\n{excel_path}")
            return
        if not output_path:
            messagebox.showwarning("Missing output", "Please specify an output GeoJSON path.")
            return

        self.btn_run.config(state=tk.DISABLED)
        self.status_var.set("Processing… This may take a moment.")
        self.master.update_idletasks()

        try:
            update_geojson_from_excel(
                excel_path=excel_path,
                output_geojson_path=output_path,
                properties_columns=self.properties_columns,
                lat_col=self.lat_col,
                lon_col=self.lon_col,
                default_location_type=default_type,
            )
            self.status_var.set(f"Success. GeoJSON updated at: {output_path}")
            messagebox.showinfo("Completed", f"GeoJSON updated successfully:\n{output_path}")
        except Exception as e:
            self.status_var.set("Error during update.")
            messagebox.showerror("Error", f"An error occurred while updating GeoJSON:\n{e}")
        finally:
            self.btn_run.config(state=tk.NORMAL)


def main() -> None:
    root = tk.Tk()
    app = AutoGeoGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
