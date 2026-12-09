# Hospital Management Dashboard

A Streamlit hospital-management demonstration based on the supplied dashboard reference.

## Features
- Dark navy dashboard shell and sidebar navigation
- KPI cards, bed occupancy, department bar chart, patient trend and appointment status charts
- SQLite database created automatically
- Patient registration, search, update and delete
- Appointments, doctors, departments, beds, billing, pharmacy, lab reports, inventory, staff, reports and settings
- CSV export for operational tables

## 1. Run in Google Colab

1. Open https://colab.research.google.com/
2. Create a new notebook.
3. Upload `app.py` and `requirements.txt` from this project (or upload the ZIP and extract it).
4. Run:

```python
!pip install -r requirements.txt
```

5. Start Streamlit in the background:

```python
!streamlit run app.py --server.port 8501 --server.address 0.0.0.0 > streamlit.log 2>&1 &
```

6. For a simple Colab preview, use the following cell:

```python
from google.colab import output
output.serve_kernel_port_as_window(8501)
```

If that Colab helper is unavailable in your runtime, use a current supported Colab port-forwarding method or test locally. Do not expose real patient data through a public tunnel.

## 2. Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 3. Upload to GitHub

1. Create a GitHub repository, e.g. `hospital-management-dashboard`.
2. Upload `app.py`, `requirements.txt`, `.gitignore`, and the `.streamlit` folder.
3. Do not upload `hospital.db`, patient data, passwords, or secrets.

## 4. Deploy on Streamlit Community Cloud

1. Visit https://share.streamlit.io/
2. Sign in with GitHub.
3. Select **New app**.
4. Choose the repository and branch.
5. Set the main file path to `app.py`.
6. Deploy.

## Important database note

The app uses SQLite for learning and demonstration. Streamlit Community Cloud local storage is not guaranteed to persist across app restarts/redeployments. For real deployment, move the database to a managed PostgreSQL service and configure credentials through Streamlit Secrets. Do not use this demo as a live hospital system without authentication, role permissions, audit logs, encrypted transport/storage, backups, privacy controls, and security review.

## Demo data

The first launch seeds demonstration records to reproduce the reference dashboard:
- 3,842 demo patients
- 58 demo doctors
- 126 appointments for the current date
- 120 beds (90 occupied and 30 available)

This data is synthetic demonstration data. The app seeds only when the corresponding table is empty.
