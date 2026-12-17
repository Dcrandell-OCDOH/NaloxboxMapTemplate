# Getting Started: Setting Up the NaloxBox Map

## Easiest path (recommended for non-technical users)

1. Install [Python 3.9+](https://www.python.org/downloads/) (check **“Add python.exe to PATH”** on Windows).
2. Double-click **`Setup Map.command`** (Mac) or **`Setup Map.bat`** (Windows).
   The first time, it installs the free helper tools the map needs (takes a few minutes, internet required). After that it opens straight away.
3. Follow the on-screen wizard:
   - Enter your **county** and **state** (downloads the border automatically)
   - Paste your free **Mapbox** public token
   - Choose your **Excel locations** file (a sample template is included) — fill it in first
   - Pick an **icon** for each location type in the file, and which types get a **restock button**
   - Optionally add feedback / Narcan / restock links
   - Click **Open map preview**, check it, then click **Save map**
4. Publish with [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site) when you’re happy with the preview.

### Updating the locations later

1. Open **`Locations File for Naloxbox.xlsx`**, add / change / remove locations, then **save and close** Excel.
2. Double-click **Setup Map** and click **Update map locations**.
   If the Excel file has a location type the map hasn't seen before, a window asks you to check its icon and restock button first. Otherwise the map updates straight away.
3. The wizard shows how many locations are now on the map, and lists any rows it had to leave off (for example a blank latitude) with their Excel row number so you can fix them.
4. To update the public website, upload `data/Extended_GeoJSON_Locations.geojson` to your GitHub repository (or push this folder).

If something isn’t working, click **Check / install helper tools** at the bottom of the Setup Map window.

### Location types and icons

The `location_type` column can hold any name — Naloxbox, Pharmacy, Library, Fire Department, and so on. The map handles **up to 20 different types**, and each one gets:

- its own pin icon and color,
- its own row in the map legend, with a checkbox to show or hide those pins and a count,
- its name shown in the pin's popup and in the “Nearest Locations” list,
- a setting for whether its pins have a **Notify to Restock** button.

Fill in the Excel file first. Setup Map then reads the types from it and lists them, each with its pin, a **Restock button** checkbox and a **Change icon…** button:

- **Making a new map:** the *Location Types* step comes right after you choose the Excel file.
- **Updating the map:** **Update map locations** shows the list only when the Excel file has a new type (marked **NEW**).
- **Anytime:** click **Location types & icons** on the Setup Map start screen.

Each icon is used by one type only. Picking an icon another type already has swaps the two. Your choices are saved in `data/Extended_GeoJSON_Locations.geojson` and kept on every later update. Spelling and capitals don't matter (`naloxbox`, `NaloxBox` and `Naloxbox` are the same type), and blank cells count as **Naloxbox**.

**Suggested icons.** A new type starts with an icon that fits its name, or the next free plain shape if nothing fits. You can change it in the list.

| A type name containing… | gets this icon |
| --- | --- |
| Vending, Machine, Kiosk, Dispenser | box |
| Naloxbox, Narcan | first-aid kit |
| Harm reduction, Syringe, Needle, SSP | needle |
| OPPP / OOPP, Overdose, Opioid, Support, Peer, Recovery, Treatment | heart & handshake |
| Pharmacy, CVS, Walgreens, Rite Aid | pill |
| Hospital, Emergency, ER | hospital |
| Clinic, Health, Medical, Doctor, Urgent care | medical cross |
| Fire, EMS, Ambulance, Rescue | flame |
| Police, Sheriff, Trooper, Jail, Probation | shield |
| Library | books |
| School, College, University, Campus | graduation cap |
| Shelter, Housing, Home, Motel, Hotel | house |
| Community, Center, Youth, Senior, Church, Faith | group of people |
| Government, County, Town, City, Office, Department, Hall, Court | government building |
| Business, Store, Shop, Market, Gas, Bar, Restaurant, Food, Pantry | storefront |
| anything else | star, diamond, triangle, square, hexagon |

Rows are checked from the top, so the first match wins: “Health Center” gets the medical cross, “Recovery Center” the heart & handshake. If two types would get the same icon, the second one gets a plain shape instead.

If a sheet has more than 20 types, the extra ones share a plain gray pin and the wizard tells you which ones. To give one of them an icon, pick it from another type (they swap), or combine similar types in Excel.

**Restock button.** Turn it on for types your team refills, such as NaloxBoxes and vending machines. Their pins then get a *Notify to Restock* button that sends your team a message (set up the restock form link in Setup Map). New types whose name suggests naloxone (Naloxbox, Narcan, vending machine…) start with it on; all others start with it off. A popup shows the *Narcan Location* line whenever the `narcanlocation` cell is filled in, whatever the restock setting.

The icons are from [Tabler Icons](https://tabler.io/icons) (free, MIT licence) and are stored in `assets/icons.js`, so the map doesn't depend on any icon service.

You can also run these from a terminal, inside the project folder:

```bash
python3 tools/setup_wizard.py     # the setup wizard
python3 tools/install_tools.py    # install the helper tools only
python3 tools/AutoGeo.py          # update map locations from the Excel file
```

---

## What’s in this folder

```text
NaloxboxMapTemplate/
├── Setup Map.command                  ← double-click to set up or update the map (Mac)
├── Setup Map.bat                      ← double-click to set up or update the map (Windows)
├── Locations File for Naloxbox.xlsx   ← your list of locations — edit this
├── README.md                          ← these instructions
│
├── index.html                         the map web page (GitHub Pages serves this)
├── config.js                          map settings: county, Mapbox token, links (written by Setup Map)
├── config.local.js                    optional: a token for this computer only, never uploaded (see “Demoing the template”)
├── assets/                            how the map looks and works
│   ├── map.js
│   ├── icons.js                           the 20 location-type icons
│   └── style.css
├── data/                              what the map shows (written by Setup Map)
│   ├── CountyBorder.geojson               the county outline
│   └── Extended_GeoJSON_Locations.geojson the location pins, made from the Excel file
│
├── tools/                             the Python scripts behind Setup Map (no need to open these)
│   ├── setup_wizard.py                    the Setup Map window
│   ├── install_tools.py                   installs the helper tools
│   ├── AutoGeo.py                         turns the Excel file into map pins
│   ├── location_types.py                  suggests an icon and restock setting for each location type
│   ├── CountyBorderUpdater.py             downloads the county outline
│   ├── requirements.txt                   the list of helper tools
│   ├── pin_images/                        pictures of the pins, shown in Setup Map
│   └── make_pin_images.py                 redraws pin_images/ after changing assets/icons.js (developers only)
└── readme-images/                     screenshots used in this README
```

Day to day you only need the first three files. `config.js` and everything in `data/` are rewritten by Setup Map, so change the Excel file (or re-run Setup Map) rather than editing them by hand.

Keep the folders as they are: the web page expects `assets/` and `data/` next to `index.html`. If you upload through the GitHub website, drag the folders in too, not just the loose files.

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

**Setup Map installs these for you automatically.** To install them without opening the wizard, run `python3 tools/install_tools.py`, or use the pip commands below.

The packages the automation tools need (also listed in `tools/requirements.txt`):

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

5. Double-click **Setup Map** — it saves your Mapbox token and settings in `config.js` and opens a preview of the map. The template comes without a token, so you add your own (see [Creation of Mapbox account](#creation-of-mapbox-account)).

---

## Creation of Mapbox account

- Create your account for [Mapbox](https://account.mapbox.com/auth/signup/?page=/)
- Open your [access tokens](https://console.mapbox.com/account/access-tokens/) and copy your **Default public token** (it starts with `pk.`)
- Paste it into Setup Map. Never use a secret token (starts with `sk.`): Setup Map won't accept one.

![Mapbox sign-up page](readme-images/mapbox_createaccount.png)

The template comes **without a token**; until you add yours, the map shows “This map needs a Mapbox token”.

**Your token will be visible on your published map.** A web page can only draw a Mapbox map if it gives the token to every visitor's browser, so anyone can find it. That is how public tokens are meant to work. To stop other websites from using it, open the token on the Mapbox tokens page and add your map's web address (for example `https://your-account.github.io`) under **URL restrictions**.

### Demoing the template with your own token

To show the template with your own token without uploading it:

1. Create an empty file named **`config.local.js`** next to `config.js`.
2. Open Setup Map and paste your token (**Edit this map**, or the token step of **Make a new map**).

While `config.local.js` exists, Setup Map saves the token there and leaves `config.js` without one:

- `config.local.js` is listed in `.gitignore`, so git never uploads it.
- The map only reads it when opened on your own computer (Setup Map's preview), never on a published site.

Delete the file to go back to keeping the token in `config.js`.

## How to Update the County Border

1. Double-click **Setup Map** and click **Make a new map**. Your current settings are filled in for you.
2. On the county step, pick the county and state, then click **Continue**. This downloads the outline from OpenStreetMap into `data/CountyBorder.geojson`.
3. Click through the remaining steps, open the preview to check it, then click **Save map**.

If the download fails, wait a minute and try again — OpenStreetMap may limit how often it can be used.

## Updating locations from Excel

**Preferred:** double-click **Setup Map** and click **Update map locations** (see [Updating the locations later](#updating-the-locations-later)).

Manual checklist:

1. Enter the naloxbox information into the "Locations File for Naloxbox" excel file

   - Address: Enter street address
   - Name: Enter location name
   - Narcan Location: Describe where the user can find the narcan
   - Hours: List the days and hours of operation for the location
   - Longitude: Enter the longitude of the location
   - Latitude: Enter the latitude of the location
   - Location_type: what kind of place it is (Naloxbox, Pharmacy, Library…). Up to 20 types, each with its own icon — see [Location types and icons](#location-types-and-icons)

2. Save and close the excel file
3. Double-click **Setup Map** and click **Update map locations**. Blank `location_type` cells are treated as Naloxbox. New location types open the icon and restock window first.

Or from a terminal in the project folder (uses the project’s Excel file unless you give another path):

```bash
python tools/AutoGeo.py
python tools/AutoGeo.py "Locations File for Naloxbox.xlsx" "data/Extended_GeoJSON_Locations.geojson"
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
