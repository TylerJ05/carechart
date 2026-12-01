# CareChart

A patient care system that helps doctors and nurses see which patients need attention first.
CSC335 Database Systems final project by **Tyler Jackson** and **Tony Branham-Wiggins**.

Built with Python (Flask) and MySQL, starting from the professor's Flask + MySQL sample.

## What it does

CareChart has two kinds of users (personas), and each one sees a different screen:

- **Doctors** see their current patients sorted by severity (Critical first), open a
  patient's chart, write prescriptions and notes, discharge patients, and view summary reports.
- **Nurses** see the patients assigned to them, with allergies and the time of each
  patient's last vitals check, record new vitals readings, and read the doctor's notes.

## Project layout

```
carechart/
├── app.py              # All screens (routes) and the SQL queries
├── database/           # Everything SQL in one place
│   ├── schema.sql      #   builds the database: CREATE TABLE for our 10 tables
│   ├── seed.sql        #   fills the tables with fake test data
│   └── demo_queries.sql #  before/after queries used in our presentation demo
├── requirements.txt    # Python packages
├── package.json        # Lets you start the app with `npm start`
├── start.js            # Used by `npm start`: finds Python on Mac or Windows
├── static/style.css    # Page styling
└── templates/          # One HTML page per screen
    ├── base.html       #   shared header, nav bar, and messages
    ├── login.html      #   login screen
    ├── doctor.html     #   Doctor: my patients, sorted by severity
    ├── nurse.html      #   Nurse: my assigned patients
    ├── patient.html    #   Shared: patient chart (vitals, prescriptions, notes)
    ├── notes_card.html #   Doctor's notes panel, used on the patient chart
    ├── prescribe.html  #   Doctor: write a prescription
    ├── reports.html    #   Doctor: summary reports
    └── error.html      #   shown if the database returns an error
```

## Setup (runbook)

You need **MySQL** and **Python 3** installed. **Node.js** is optional (only for `npm start`).

> **Tips**
> - Run commands **one line at a time**. If you paste two `mysql` lines at once, the second
>   line gets read as your password and you get "Access denied".
> - When MySQL asks for your password, **nothing appears as you type**. That is normal.
>   Type it and press Enter.

### 1. Create the database user

Log in to MySQL as the admin (root) user:

```bash
mysql -u root -p
```

When the prompt changes to `mysql>`, you are typing SQL instead of terminal commands. Run:

```sql
CREATE USER 'carechart_user'@'localhost' IDENTIFIED BY 'change_me';
```

Type `exit` to get back to the normal terminal.

### 2. Build the database and load the seed data

From inside the `carechart` folder, run these **one at a time**:

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/seed.sql
```

`schema.sql` builds the 10 tables and `seed.sql` fills them with fake data.
No message after the password means it worked.

Then log back in with `mysql -u root -p` and give the app's user access to
only the CareChart database:

```sql
GRANT SELECT, INSERT, UPDATE ON carechart.* TO 'carechart_user'@'localhost';
FLUSH PRIVILEGES;
```

Type `exit` when done.

### 3. Run the app

**Option A: npm (Mac or Windows).** The first run also sets up the Python packages:

```bash
npm start
```

**Option B: Python directly.**

```bash
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open **http://localhost:3000** and log in with one of the test accounts below.
Press `Ctrl + C` in the terminal to stop the app.

### Test logins

All test accounts use the password **`password123`**.

| Persona | Username | Name        |
|---------|----------|-------------|
| Doctor  | drsmith  | Sarah Smith |
| Doctor  | drpatel  | James Patel |
| Doctor  | drlopez  | Maria Lopez |
| Nurse   | nlee     | Emily Lee   |
| Nurse   | nbrown   | David Brown |
| Nurse   | nkim     | Grace Kim   |

### Reset the test data

To put the database back to its starting data (for example, after discharging
patients while testing), run step 2's two `mysql` commands again. `schema.sql`
deletes and rebuilds the database, so it is safe to re-run. The app's user and
its permissions stay in place.

### Windows notes

- **`mysql` is not recognized:** Windows doesn't know where MySQL is installed.
  Use MySQL Workbench (open each `.sql` file and click the lightning bolt), or the
  full path, for example:
  `"C:\Program Files\MySQL\MySQL Server 9.1\bin\mysql" -u root -p`
  (check your version folder with `dir "C:\Program Files\MySQL"`).
- **Use Command Prompt, not PowerShell,** for `mysql -u root -p < database/schema.sql`.
  PowerShell does not understand the `<`.

### Mac note

- **`command not found: mysql`:** MySQL is installed but the terminal can't find it.
  Run this once, then try again:
  ```bash
  echo 'export PATH="/usr/local/mysql/bin:$PATH"' >> ~/.zshrc
  source ~/.zshrc
  ```

### Connection settings (optional)

The app connects with these defaults. You only need to change them if your
setup is different. Set any of them as an environment variable to override it.

| Variable      | Default          |
|---------------|------------------|
| `DB_HOST`     | `127.0.0.1`      |
| `DB_PORT`     | `3306`           |
| `DB_USER`     | `carechart_user` |
| `DB_PASSWORD` | `change_me`      |
| `DB_NAME`     | `carechart`      |

## The database

| Table        | What it holds |
|--------------|---------------|
| Department   | Hospital departments and their floor |
| Staff        | Doctors and nurses, with their logins |
| Room         | Rooms, their department, and how many patients each holds |
| Patient      | Personal info and allergies |
| Severity     | Critical, High, Moderate, Low (priority 1 to 4, used for sorting) |
| Medication   | Medicine names and units (mg, mL) |
| Admission    | One row per hospital stay: links a patient to a room, doctor, nurse, and severity |
| Vitals       | Temperature, heart rate, blood pressure, and oxygen readings over time |
| Prescription | Which medication, dose, and how often, for an admission |
| DoctorNote   | Notes a doctor writes on a patient's chart, with the time they were written |

**Integrity rules:** primary keys, foreign keys, `NOT NULL`, `UNIQUE`, `DEFAULT`,
and `CHECK` constraints (for example, temperature must be 90 to 110 °F and a
discharge date can't be before the admit date).

**Seed data:** 4 departments, 9 rooms, 6 staff, 12 patients, 10 medications,
15 admissions (10 still admitted, 5 discharged), 28 vitals readings, and
22 prescriptions, and 6 doctor's notes. Dates are set relative to the current time (for example,
`NOW() - INTERVAL 2 DAY`), so the data always looks recent.

## SQL queries

Every query uses `%s` placeholders, with values passed separately. User input is
always treated as data, never as SQL code, which protects against SQL injection.

| Done | Where (`app.py`) | What the query does | SQL used | Owner |
|------|------------------|---------------------|----------|-------|
| [x] | `database/schema.sql` | Builds the 10 tables | CREATE TABLE, keys, CHECK | |
| [x] | `database/seed.sql` | Fills the tables with fake data | INSERT | |
| [x] | `login()` | Finds the staff member by username | SELECT ... WHERE | |
| [x] | `doctor_dashboard()` | Doctor's current patients, most urgent first | JOIN, LEFT JOIN, IS NULL, ORDER BY | |
| [x] | `nurse_dashboard()` | Nurse's patients with allergies and last vitals time | JOIN, scalar subquery, MAX | |
| [x] | `patient_chart()` | Patient and admission details | JOIN (Staff joined twice), CONCAT | |
| [x] | `patient_chart()` | Vitals history, newest first | JOIN, ORDER BY ... DESC | |
| [x] | `patient_chart()` | Prescriptions, active ones first | JOIN, CASE in ORDER BY | |
| [x] | `prescribe()` | Medication list for the dropdown | SELECT ... ORDER BY | |
| [x] | `prescribe()` | Saves a new prescription | INSERT | |
| [x] | `discharge()` | Sets the discharge date (own patients only) | UPDATE ... WHERE | |
| [x] | `record_vitals()` | Saves a new vitals reading | INSERT | |
| [x] | `add_note()` | Saves a new doctor's note | INSERT | |
| [x] | `patient_chart()` | Doctor's notes, newest first | JOIN, ORDER BY ... DESC | |
| [x] | `reports()` | Current patients per department and severity | GROUP BY, COUNT | |
| [x] | `reports()` | Average length of stay per department | GROUP BY, AVG, DATEDIFF | |
| [x] | `reports()` | Patients with no vitals in the last 4 hours | NOT IN subquery, INTERVAL | |

## Demo queries

`database/demo_queries.sql` holds the queries we run in MySQL Workbench during the
presentation. Each one is run before and after an action in the app (writing a
prescription, discharging a patient, recording vitals, writing a note) to show the database changing.
Open it in Workbench with File > Open SQL Script, run `USE carechart;`, then run one
query at a time.

## Security notes

- **SQL injection:** all queries use `%s` placeholders (parameterized queries).
- **Limited database user:** the app connects as `carechart_user`, which can only
  read, add, and update data in the CareChart database. It cannot delete data or
  change other databases.
- **Passwords:** test passwords are stored as plain text to keep this school project
  simple. A real hospital system would store hashed passwords.

## Third-party libraries

| Library | Why we use it | License |
|---------|---------------|---------|
| Flask | Web framework: screens (routes), HTML templates, login sessions | BSD-3-Clause |
| mysql-connector-python | Connects Python to MySQL | GPL-2.0 |

`start.js` and `package.json` are our own small files. They only let `npm start`
run the Python app; they don't use any npm packages.
