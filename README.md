# Getting Started: Setting Up the NaloxBox Map

To edit and deploy the NaloxBox map, you will need the following tools, accounts, and some basic coding experience. Please follow the checklist below to ensure you have everything set up before you begin.

---

## 1. Required Accounts

- **Mapbox Account**  
  Sign up at: [Mapbox Signup](https://account.mapbox.com/auth/signup/?page=/)  
  _Purpose: To access Mapbox APIs and obtain your access token for map display._

- **Formspree Account**  
  Register at: [Formspree Signup](https://formspree.io/register)  
  _Purpose: To handle form submissions (if your map includes a contact or feedback form)._

- **GitHub Account**  
  Sign up at: [GitHub](https://github.com/signup?source=form-home-signup&user_email=)  
  _Purpose: To access, edit, and version-control the project code._

---

## 2. Required Software

- **Microsoft Excel**  
  _Purpose: To manage and update location data for the map._

- **Power Automate**  
  _Purpose: To automate emails being sent from Formspree to specific people_

- **Microsoft Forms**  
  _Purpose: To capture the feedback of users of the naloxbox map to map adjustments the map_

- [**Visual Studio Code**](https://code.visualstudio.com/download)  
   _Purpose: To edit code files (HTML, CSS, JavaScript, Python) with syntax highlighting, extensions, and integrated terminal for running scripts. VS Code is a free, user-friendly code editor recommended for this project._

- [**Python 3.9+**](https://www.python.org/downloads/release/python-390/) 
  _Purpose: To run scripts that automate updating map data, such as converting Excel location files to GeoJSON and updating county borders. Python 3.9+ is required for compatibility with the provided automation scripts._

---

## Python packages to install

Install the required Python packages for the automation tools:

- pandas – reads Excel files
- openpyxl – Excel engine used by pandas for .xlsx
- geojson – builds and writes GeoJSON
- requests – fetches county borders from OpenStreetMap
- tkinter – included with standard Python on Windows (no install needed)

Using PowerShell:

```bash
py -m pip install pandas openpyxl geojson requests
```

Or:

```bash
pip install pandas openpyxl geojson requests
```

Note: You only need `xlrd` if you plan to read legacy `.xls` files.

## 3. Coding Skills Needed

You should be comfortable with the following technologies to edit and maintain the NaloxBox map:

- **HTML** – for editing the structure of the web page.
- **CSS** – for styling the map and page elements.
- **JavaScript** – for map interactivity and data handling.
- **Python** – for processing and converting location data (e.g., using scripts to generate GeoJSON).

---

## Start from this template (no fork)

### For users starting a new project

1. Visit the repository on GitHub and click `Use this template` → `Create a new repository`.
2. Name your new repository and choose `Public` or `Private`.
3. Click `Create repository`.
4. Clone your new repository and open it locally:

```bash
git clone https://github.com/<your-account>/<your-new-repo>.git
cd <your-new-repo>
```

5. Add your Mapbox access token in `map.js` where indicated, then open `index.html` in a browser (or serve locally).

---

## Creation of Mapbox account

- Create your account for [Mapbox](https://account.mapbox.com/auth/signup/?page=/)
- Create an [access token](https://console.mapbox.com/account/access-tokens/)
- Copy that token key


## How to Update the County Border

1. Install Python 3.9+.
2. Double-click `CountyBorderUpdater.py` (or run `python CountyBorderUpdater.py`). A small window opens.
3. Enter the county and state, e.g. `Orange County` and `New York`.
4. Click "Update Border". This fetches the boundary from OpenStreetMap and saves it to `CountyBorder.geojson` (you can select a different path if you want).
5. Open or refresh `index.html` in your browser. The map will automatically fit to the new county border.

If the fetch fails, wait a minute and try again — OSM services may rate-limit requests.

## Updating locations from Excel

1. Enter the naloxbox information into the "Locations File for Naloxbox" excel file

   - Address: Enter street address
   - Name: Enter location name
   - Narcan Location: Describe where the user can find the narcan
   - Hours: List the days and hours of operation for the location
   - Longitude: Enter the longitude of the location
   - Latitude: Enter the latitude of the location
   - Location_type: (naloxbox,dispenser, etc)

2. Save and close the excel file
3. Run the gui_autogeo.py
   <br>
   ![GUI screenshot](Pictures/gui_autogeo/gui_autogeo%201.png)
   <br>
   - Updated Locations Excel: This is the "Locations File for Naloxbox.xlsx". Browse for this location.
   - Output GeoJSON: Find the location of the "Extended_GeoJSON_Locations.geojson".
   - Default location_type (if missing): It's defaulted to a naloxbox (This is so the marker will match on the map).
   - Update GeoJSON: Press this button and it will update the "Extended_GeoJSON_Locations.geojson" file.

```bash
python AutoGeo.py excel "Locations File for Naloxbox.xlsx" "Extended_GeoJSON_Locations.geojson"
```

## Creating Feedback Survey

If you want to remove the feedback survey you can do so for your map and if would like to add it please follows the directions below:

1. Select a survey platform (i.e Microsoft Forms, Survey Monkey. Google Forms, etc). If you select Microsoft Forms you can use this [link}(https://forms.office.com/Pages/ShareFormPage.aspx?id=eNJirltrzk6qebofSu9Xq7x3SBdK4UNDrceMkQ1YzENUMjRVWDhZVUUwQThDOUNXUU1YM0oyUjJYSy4u&sharetoken=6gByG1EdQYscmdnPRrSO) to duplicate the survey
2. If you would like to use a different survey platform i will list the questions down below:

```
Question 1: How easy was it for you to find the information you were looking for on the map?
  A. Very easy
  B. Easy
  C. Neutral
  D. Difficult
  E. Very Difficult

Question 2: Did you encounter any accessibility issues while using the map? (e.g., difficulty navigating, readability issues, etc.)?
  A. Yes
  B. No

Question 3: If yes, please describe the issues you encountered:

Question 4: What device did you use to access the map?
  A. Desktop Computer
  B. Laptop
  C. Tablet
  D. Smartphone

Question 5: Do you have any suggestions on how we can improve the map to make it more accessible and useful?
```

## Creating an information page for Naloxone

You can either create a new source or link to an existing source to include information on Naloxone.
In the 'index.html' you have replace the link in this line of code with the new source of the information:

```bash
<div class="feedback-section">
   <h4><a href="https://www.orangecountygov.com/2631/23761/Naloxone-Narcan" target="_blank" class="feedback-link">
        Learn More About Naloxone (Narcan)</a></h4>
```

## Publishing Map using GitHub Pages
- Use the following [GithHub Link](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site) to create a GitHub Pages Site. This will allow you publish the map to a static server for free.

---
