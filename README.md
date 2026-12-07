# WAMC — Smart Bar Monitoring for Safer Nightlife

> **About this repository:** WAMC was a group project for *Proyecto de Ingeniería Informática II* in the Computer Engineering degree at Universidad Europea de Madrid (2025–26). The original repository is **private** in the course's GitHub Classroom organisation (`ProyectoInformatica/pii25-wamc`). This is a public portfolio copy with the **complete commit history and all branches**. I committed under **[@u3zuri](https://github.com/u3zuri)**, my previous GitHub account.

WAMC is an IoT monitoring platform for a "street of bars". ESP32 sensors (crowdedness, air quality, light and cameras) send live data to a Python desktop app that has a separate dashboard for each of four user roles:

| Role | What they can do |
|---|---|
| **Citizens** | Search and filter bars by district, compare crowdedness and air quality, explore the interactive crowdedness map, request to open a bar |
| **Bar owners** | Monitor live sensor data and cameras, view ownership history, send update / transfer / deletion / new-sensor requests, message the police and others |
| **City council** | Review and approve requests, manage districts, venues and licenses, view weekly and historical nightlife reports |
| **Police officers** | View live camera streams filtered by bar, see recent captures and venue details, create officer accounts or request officers for other districts |

**Tech stack:** Python · CustomTkinter / Tkinter · MySQL · ESP32 sensors · MVC architecture

### Highlights
- **Sensor data to decisions:** readings from distance, air-quality (AQI), light (LDR) and camera sensors are stored in MySQL. The app aggregates them into occupancy levels, hourly trends, peak hours and busiest-venue reports.
- **Relational database design:** a normalised schema with more than 25 tables covering users, roles, districts, bars, sensors, readings and request workflows. It was designed from UML and ER diagrams.
- **Multi-role access:** four role-based dashboards, plus approval workflows that link citizens, bar owners, the city council and the police.
- **Teamwork at scale:** 5 developers and dozens of feature branches and pull requests, run in Scrum sprints with a shared product backlog.
- **Bilingual UI:** the whole interface switches between English and Spanish.

> No hardware is needed to try the app: the database comes seeded with a week of demo sensor readings.

## Screenshots

| City council dashboard | All-time report |
|---|---|
| ![City council dashboard](docs/screenshots/6_city_council_dashboard.png) | ![All-time report](docs/screenshots/7_all_time_report.png) |
| **Crowdedness map** | **Citizen dashboard** |
| ![Crowdedness map](docs/screenshots/3_crowdedness_map.png) | ![Citizen dashboard](docs/screenshots/2_citizen_dashboard.png) |
| **Bar owner dashboard** | **Police dashboard** |
| ![Bar owner dashboard](docs/screenshots/4_bar_owner_dashboard.png) | ![Police dashboard](docs/screenshots/5_police_dashboard.png) |

---

## Team

| Member | GitHub |
|---|---|
| Wesley Lim Morco | [@wesleylim-morco](https://github.com/wesleylim-morco) (committed as [@u3zuri](https://github.com/u3zuri)) |
| Christopher Clarke | [@cclarkee41](https://github.com/cclarkee41) |
| Waseem Adawin | [@WaseemAda](https://github.com/WaseemAda) |
| Albert Mhula | [@Impxct2k](https://github.com/Impxct2k) |
| Miqueas Xander Doblas Martín | [@MickeyX-P](https://github.com/MickeyX-P) |

All five of us built WAMC together. The credit for the project belongs to the whole team.

## My contributions

- **Database design:** designed the architecture of the whole database (UML and ER diagrams) and implemented it together with Christopher Clarke.
- **City council dashboard:** built the full dashboard, including the weekly and all-time **report logic** (`CCouncil-Dashboard`, `cc-report-logic`, `cc_dash`, `cc-bar-info-button`).
- **Historical data dashboard:** built the historical data view end to end (`Historical-Data-Dashboard`).
- **Crowdedness map:** Waseem built the first version. I later refactored the whole map into its current form, with a redesigned look, district grouping, filters, sorting and zoom (`crowdedness-map-fixes`).
- **Bug fixing and refactoring** across the app (`cc-fixes-1705`, `Semester-One-Fixes`, `db-code-refactoring`, `MVC-Change`).

---

## Running the app

### Requirements
- Python 3.10 or newer
- MySQL Server running locally
- The Python packages in `requirements.txt`

### 1. Create and activate a virtual environment

Mac/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Import the database
`WAMC.sql` creates and fills a MySQL database called `wamc`. If the database already exists, the script drops it and creates it again.

```bash
mysql -u root -p < WAMC.sql
# if MySQL runs on port 3307:
mysql -u root -p -P 3307 < WAMC.sql
```

You can also import it with MySQL Workbench.

### 4. Configure the database login
`Model/db.py` reads the connection settings from environment variables:

```
DB_HOST=localhost
DB_PORT=3307
DB_USER=root
DB_PASSWORD=
DB_NAME=wamc
```

If your MySQL setup is different, set the variables before you run the app. For example, on Mac/Linux:
```bash
export DB_PASSWORD=your_mysql_password
```
On Windows PowerShell:
```powershell
$env:DB_PASSWORD="your_mysql_password"
```

### 5. Run
```bash
python main.py   # or python3 main.py
```

### Demo accounts
Every seeded demo account uses the password `12345`.

| Role | Email |
|---|---|
| Citizen | alex@gmail.com |
| Bar owner | chris@gmail.com |
| Police officer | albert@gmail.com |
| City council | wesley@gmail.com |

### Troubleshooting
- **The app can't connect to MySQL:** make sure MySQL is running and that the `DB_*` variables match your setup.
- **UI or image packages are missing:** run `pip install -r requirements.txt` again inside the virtual environment.
