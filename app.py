import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, datetime, timedelta
from pathlib import Path
import random

# =========================================================
# HOSPITAL MANAGEMENT DASHBOARD
# Streamlit + SQLite + Plotly
# =========================================================
st.set_page_config(
    page_title="Hospital Management Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB_PATH = Path("hospital.db")
DEPARTMENTS = ["General Medicine", "Cardiology", "Orthopedics", "Pediatrics", "Gynecology"]

# ---------- Visual design ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: Inter, sans-serif; }
.stApp { background: linear-gradient(135deg,#071a38 0%,#102b50 55%,#071a38 100%); color:#101828; }
[data-testid="stHeader"] { background: rgba(0,0,0,0); }
.block-container { padding-top: 1.0rem; padding-bottom: 2rem; max-width: 1600px; }
section[data-testid="stSidebar"] { background: #061a38; border-right:1px solid #244a78; }
section[data-testid="stSidebar"] * { color:#eef5ff; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    background:transparent; border-radius:12px; padding:9px 12px; margin:2px 0;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:#263f75; }
.hero-title { color:white; font-size:clamp(28px,3.2vw,48px); font-weight:800; line-height:1.05; margin:0; }
.hero-sub { color:#11d5ee; font-size:clamp(28px,3.2vw,48px); font-weight:800; line-height:1.1; margin:0; }
.hero-icon { font-size:54px; }
.hospital-card {
    background:#f4f8ff; border:1px solid #d8e4f3; border-radius:18px;
    padding:18px 20px; min-height:130px; box-shadow:0 5px 16px rgba(0,0,0,.12);
}
.metric-label { color:#26364c; font-size:14px; font-weight:600; margin-top:8px; }
.metric-value { color:#101828; font-size:30px; font-weight:800; line-height:1.2; }
.metric-icon { font-size:27px; }
.metric-change { color:#16a34a; font-size:14px; font-weight:700; }
.panel {
    background:#f4f8ff; border:1px solid #d8e4f3; border-radius:18px;
    padding:17px 20px; box-shadow:0 5px 16px rgba(0,0,0,.12); margin-bottom:12px;
}
.panel h3 { color:#101828; font-size:21px; font-weight:800; margin:0 0 12px 0; }
.section-title { color:white; font-size:25px; font-weight:800; margin:4px 0 14px 0; }
.small-muted { color:#52647b; font-size:12px; }
div[data-testid="stForm"] { background:#f4f8ff; padding:18px; border-radius:14px; }
.stButton>button, .stDownloadButton>button, div[data-testid="stFormSubmitButton"]>button {
    border-radius:10px; font-weight:700; border:0; min-height:40px;
}
.stButton>button[kind="primary"], div[data-testid="stFormSubmitButton"]>button {
    background:linear-gradient(90deg,#5421db,#7b35ef); color:white;
}
div[data-testid="stDataFrame"] { background:#f4f8ff; border-radius:12px; }
div[data-testid="stMetric"] { background:#f4f8ff; padding:12px; border-radius:12px; }
.stTextInput input, .stNumberInput input, .stDateInput input, .stSelectbox div, .stTextArea textarea {
    border-radius:9px;
}
hr { border-color:#24466e; }
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

# ---------- Database helpers ----------
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def query_df(sql, params=()):
    with get_conn() as conn:
        return pd.read_sql_query(sql, conn, params=params)

def execute(sql, params=()):
    with get_conn() as conn:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid

def init_db():
    with get_conn() as conn:
        c = conn.cursor()
        c.executescript("""
        CREATE TABLE IF NOT EXISTS patients(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, age INTEGER,
            gender TEXT, phone TEXT, blood_group TEXT, address TEXT,
            registered_on TEXT, status TEXT DEFAULT 'Active'
        );
        CREATE TABLE IF NOT EXISTS doctors(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            specialization TEXT, department TEXT, phone TEXT, email TEXT,
            status TEXT DEFAULT 'Active'
        );
        CREATE TABLE IF NOT EXISTS appointments(
            id INTEGER PRIMARY KEY AUTOINCREMENT, patient_name TEXT NOT NULL,
            doctor_name TEXT, department TEXT, appointment_date TEXT,
            appointment_time TEXT, status TEXT DEFAULT 'Scheduled', notes TEXT
        );
        CREATE TABLE IF NOT EXISTS beds(
            id INTEGER PRIMARY KEY AUTOINCREMENT, bed_number TEXT UNIQUE,
            ward TEXT, bed_type TEXT, status TEXT DEFAULT 'Available',
            patient_name TEXT
        );
        CREATE TABLE IF NOT EXISTS departments(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE,
            head TEXT, location TEXT, phone TEXT
        );
        CREATE TABLE IF NOT EXISTS bills(
            id INTEGER PRIMARY KEY AUTOINCREMENT, patient_name TEXT,
            description TEXT, amount REAL, paid REAL DEFAULT 0,
            bill_date TEXT, status TEXT DEFAULT 'Unpaid'
        );
        CREATE TABLE IF NOT EXISTS medicines(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT,
            category TEXT, quantity INTEGER, unit_price REAL,
            expiry_date TEXT, supplier TEXT
        );
        CREATE TABLE IF NOT EXISTS lab_reports(
            id INTEGER PRIMARY KEY AUTOINCREMENT, patient_name TEXT,
            test_name TEXT, result TEXT, report_date TEXT, status TEXT
        );
        CREATE TABLE IF NOT EXISTS inventory(
            id INTEGER PRIMARY KEY AUTOINCREMENT, item_name TEXT,
            category TEXT, quantity INTEGER, unit TEXT, location TEXT
        );
        CREATE TABLE IF NOT EXISTS staff(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT,
            role TEXT, department TEXT, phone TEXT, shift TEXT,
            status TEXT DEFAULT 'Active'
        );
        CREATE TABLE IF NOT EXISTS settings(
            key TEXT PRIMARY KEY, value TEXT
        );
        """)
        conn.commit()

    # Seed only once, so user data is not overwritten.
    if query_df("SELECT COUNT(*) AS n FROM departments").iloc[0]["n"] == 0:
        for d in DEPARTMENTS:
            execute("INSERT INTO departments(name,head,location,phone) VALUES(?,?,?,?)",
                    (d, "Department Head", "Main Block", "0300-0000000"))

    if query_df("SELECT COUNT(*) AS n FROM patients").iloc[0]["n"] == 0:
        first = ["Rahul","Priya","Amit","Neha","Ahmed","Sara","Usman","Ayesha","Bilal","Fatima"]
        last = ["Sharma","Desai","Patel","Gupta","Khan","Ali","Hussain","Malik","Rao","Singh"]
        rows = []
        for i in range(3842):
            rows.append((f"{first[i%len(first)]} {last[(i*3)%len(last)]} {i+1}",
                         random.randint(1,85), random.choice(["Male","Female"]),
                         f"03{random.randint(100000000,999999999)}",
                         random.choice(["A+","A-","B+","B-","O+","O-","AB+","AB-"]),
                         "Demo City", date.today().isoformat(), "Active"))
        with get_conn() as conn:
            conn.executemany("""INSERT INTO patients(name,age,gender,phone,blood_group,address,registered_on,status)
                                VALUES(?,?,?,?,?,?,?,?)""", rows)
            conn.commit()

    if query_df("SELECT COUNT(*) AS n FROM doctors").iloc[0]["n"] == 0:
        rows = []
        for i in range(58):
            dept = DEPARTMENTS[i % len(DEPARTMENTS)]
            rows.append((f"Dr. {['A. Verma','S. Khan','R. Mehta','P. Rao','M. Ali'][i%5]} {i+1}",
                         dept, dept, f"0300-{1000000+i}", f"doctor{i+1}@hospital.demo", "Active"))
        with get_conn() as conn:
            conn.executemany("""INSERT INTO doctors(name,specialization,department,phone,email,status)
                                VALUES(?,?,?,?,?,?)""", rows)
            conn.commit()

    if query_df("SELECT COUNT(*) AS n FROM beds").iloc[0]["n"] == 0:
        rows = []
        for i in range(120):
            status = "Occupied" if i < 90 else "Available"
            rows.append((f"B-{i+1:03}", ["General Ward","Cardiac Ward","Pediatric Ward"][i%3],
                         "Standard", status, f"Demo Patient {i+1}" if status == "Occupied" else None))
        with get_conn() as conn:
            conn.executemany("INSERT INTO beds(bed_number,ward,bed_type,status,patient_name) VALUES(?,?,?,?,?)", rows)
            conn.commit()

    if query_df("SELECT COUNT(*) AS n FROM appointments").iloc[0]["n"] == 0:
        rows = []
        statuses = ["Completed"]*78 + ["Scheduled"]*32 + ["In Progress"]*10 + ["Cancelled"]*6
        random.shuffle(statuses)
        names = ["Rahul Sharma","Priya Desai","Amit Patel","Neha Gupta"]
        docs = ["Dr. A. Verma","Dr. S. Khan","Dr. R. Mehta","Dr. P. Rao"]
        depts = ["Cardiology","Gynecology","Orthopedics","Pediatrics"]
        for i in range(126):
            rows.append((names[i%4] if i<4 else f"Demo Patient {i+1}",
                         docs[i%4], depts[i%4], date.today().isoformat(),
                         f"{8+i//2:02d}:{(i%2)*30:02d}", statuses[i], "Demonstration appointment"))
        with get_conn() as conn:
            conn.executemany("""INSERT INTO appointments(patient_name,doctor_name,department,appointment_date,
                                appointment_time,status,notes) VALUES(?,?,?,?,?,?,?)""", rows)
            conn.commit()

    if query_df("SELECT COUNT(*) AS n FROM medicines").iloc[0]["n"] == 0:
        samples = [("Paracetamol","Tablet",500,2.5,"2027-12-31","ABC Pharma"),
                   ("Amoxicillin","Capsule",220,8.0,"2027-08-31","Health Med"),
                   ("Vitamin C","Tablet",150,3.0,"2027-10-31","ABC Pharma"),
                   ("Insulin","Injection",45,450.0,"2027-06-30","Care Pharma")]
        with get_conn() as conn:
            conn.executemany("INSERT INTO medicines(name,category,quantity,unit_price,expiry_date,supplier) VALUES(?,?,?,?,?,?)", samples)
            conn.commit()

    if query_df("SELECT COUNT(*) AS n FROM inventory").iloc[0]["n"] == 0:
        samples = [("Surgical Gloves","Medical",500,"Pairs","Store A"),
                   ("Face Masks","Safety",1200,"Pieces","Store A"),
                   ("Wheelchair","Equipment",12,"Units","Emergency"),
                   ("Oxygen Cylinder","Equipment",25,"Units","Ward 1")]
        with get_conn() as conn:
            conn.executemany("INSERT INTO inventory(item_name,category,quantity,unit,location) VALUES(?,?,?,?,?)", samples)
            conn.commit()

init_db()

# ---------- Common UI helpers ----------
def heading(title, subtitle=None):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.caption(subtitle)

def metric_card(icon, label, value, change=None, accent="#1d4ed8"):
    change_html = f'<div class="metric-change">{change}</div>' if change else ""
    st.markdown(f"""
    <div class="hospital-card">
      <div class="metric-icon">{icon}</div>
      <div class="metric-label">{label}</div>
      <div style="display:flex;align-items:baseline;gap:12px;flex-wrap:wrap">
        <div class="metric-value">{value}</div>{change_html}
      </div>
    </div>""", unsafe_allow_html=True)

def panel_title(title, right=None):
    st.markdown(f'<div class="panel"><h3>{title}</h3>', unsafe_allow_html=True)

def show_table(df, height=350):
    if df.empty:
        st.info("No records found.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True, height=height)

def csv_download(df, filename):
    st.download_button("⬇️ Download CSV", df.to_csv(index=False).encode("utf-8"),
                       file_name=filename, mime="text/csv")

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("""
    <div style="padding:10px 5px 18px 5px;text-align:center">
      <div style="font-size:38px">🏥</div>
      <div style="font-size:20px;font-weight:800">Hospital HMS</div>
      <div style="font-size:11px;color:#8fb4df">MANAGEMENT PORTAL</div>
    </div>
    """, unsafe_allow_html=True)
    pages = ["Dashboard","Patients","Appointments","Doctors","Departments","Ward & Beds",
             "Billing","Pharmacy","Lab Reports","Inventory","Staff","Reports","Settings"]
    icons = ["🏠","👥","🗓️","🩺","▦","🛏️","💳","💊","🧪","📦","👨‍⚕️","📊","⚙️"]
    page = st.radio("MAIN MENU", pages, format_func=lambda x: f"{icons[pages.index(x)]}  {x}",
                    label_visibility="collapsed")
    st.markdown("---")
    st.caption("Hospital Management System")
    st.caption("Demo version • SQLite database")

# ---------- Top header ----------
col_a, col_b = st.columns([4,1])
with col_a:
    st.markdown('<div style="display:flex;gap:16px;align-items:center"><div class="hero-icon">💙</div><div><div class="hero-title">Hospital Management</div><div class="hero-sub">Dashboard</div></div></div>', unsafe_allow_html=True)
with col_b:
    st.markdown("<div style='text-align:right;color:white;padding-top:18px;font-size:14px'>🔔 &nbsp; 👤<br>Administrator</div>", unsafe_allow_html=True)

search = st.text_input("🔎 Search patient, doctor, or appointment...", placeholder="Search patient, doctor, or appointment...", label_visibility="collapsed")
if search.strip():
    results = query_df("""SELECT id, name AS record, phone AS detail, 'Patient' AS type FROM patients WHERE name LIKE ? OR phone LIKE ?
                          UNION ALL SELECT id, name, phone, 'Doctor' FROM doctors WHERE name LIKE ? OR phone LIKE ?
                          UNION ALL SELECT id, patient_name, doctor_name, 'Appointment' FROM appointments WHERE patient_name LIKE ? OR doctor_name LIKE ? LIMIT 30""",
                       tuple([f"%{search}%"]*6))
    st.markdown("**Search results**")
    show_table(results, 220)

# ---------- Dashboard ----------
if page == "Dashboard":
    heading("Hospital Overview", f"Live hospital summary • {date.today().strftime('%A, %d %B %Y')}")
    total_patients = int(query_df("SELECT COUNT(*) n FROM patients").iloc[0]["n"])
    today_appts = int(query_df("SELECT COUNT(*) n FROM appointments WHERE appointment_date=?", (date.today().isoformat(),)).iloc[0]["n"])
    active_doctors = int(query_df("SELECT COUNT(*) n FROM doctors WHERE status='Active'").iloc[0]["n"])
    occupied = int(query_df("SELECT COUNT(*) n FROM beds WHERE status='Occupied'").iloc[0]["n"])
    available = int(query_df("SELECT COUNT(*) n FROM beds WHERE status='Available'").iloc[0]["n"])
    total_beds = occupied + available

    k1,k2,k3,k4 = st.columns(4)
    with k1: metric_card("👥","Total Patients",f"{total_patients:,}","↑ +12%")
    with k2: metric_card("🗓️","Today's Appointments",f"{today_appts:,}","↑ +8%")
    with k3: metric_card("🩺","Active Doctors",f"{active_doctors:,}")
    with k4: metric_card("🛏️","Available Beds",f"<span style='color:#16a34a'>{available}</span> / {total_beds}")

    st.write("")
    left, right = st.columns([1,1.25])
    with left:
        st.markdown('<div class="panel"><h3>Bed Occupancy</h3>', unsafe_allow_html=True)
        fig = go.Figure(data=[go.Pie(labels=["Occupied","Available"], values=[occupied,available],
                                     hole=.68, marker=dict(colors=["#6425df","#35b6e8"]),
                                     textinfo="none", sort=False)])
        fig.update_layout(height=235, margin=dict(l=0,r=0,t=0,b=0), showlegend=True,
                          legend=dict(orientation="h",y=-.08), paper_bgcolor="#f4f8ff",
                          annotations=[dict(text=f"{round(occupied/total_beds*100) if total_beds else 0}%",
                                            x=.5,y=.5,font_size=27,showarrow=False)])
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
        st.markdown('</div>',unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel"><h3>Patients by Department</h3>', unsafe_allow_html=True)
        dept_df = pd.DataFrame({"Department":DEPARTMENTS,"Patients":[640,420,360,280,210]})
        fig = px.bar(dept_df,x="Patients",y="Department",orientation="h",text="Patients",
                     color="Department",color_discrete_sequence=["#6425df","#2677e8","#18b9c9","#f59e0b","#e84d91"])
        fig.update_traces(textposition="outside",marker_line_width=0)
        fig.update_layout(height=235,margin=dict(l=0,r=25,t=0,b=0),showlegend=False,
                          paper_bgcolor="#f4f8ff",plot_bgcolor="#f4f8ff",
                          xaxis=dict(visible=False),yaxis=dict(title=None,autorange="reversed"))
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
        st.markdown('</div>',unsafe_allow_html=True)

    left, right = st.columns([1.25,1])
    with left:
        st.markdown('<div class="panel"><h3>Patient Trend (Last 7 Days)</h3>', unsafe_allow_html=True)
        trend = pd.DataFrame({"Day":["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],"Patients":[100,165,200,200,280,280,375]})
        fig = px.area(trend,x="Day",y="Patients",markers=True)
        fig.update_traces(line_color="#6425df",fillcolor="rgba(100,37,223,.28)",marker=dict(color="#6425df",size=8))
        fig.update_layout(height=220,margin=dict(l=0,r=5,t=5,b=0),paper_bgcolor="#f4f8ff",
                          plot_bgcolor="#f4f8ff",yaxis=dict(range=[0,420],gridcolor="#dbe5f1"),
                          xaxis=dict(title=None,gridcolor="#f4f8ff"))
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
        st.markdown('</div>',unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel"><h3>Appointment Status</h3>', unsafe_allow_html=True)
        status_df = query_df("SELECT status,COUNT(*) AS total FROM appointments WHERE appointment_date=? GROUP BY status",
                             (date.today().isoformat(),))
        if status_df.empty:
            status_df = pd.DataFrame({"status":["Completed","Scheduled","In Progress","Cancelled"],"total":[78,32,10,6]})
        fig = go.Figure(data=[go.Pie(labels=status_df.status,values=status_df.total,hole=.65,
                    marker=dict(colors=["#19bd55","#1599df","#f4a500","#e94d91"]),textinfo="none")])
        fig.update_layout(height=220,margin=dict(l=0,r=0,t=0,b=0),paper_bgcolor="#f4f8ff",
                          legend=dict(orientation="v",x=1.0,y=.8),
                          annotations=[dict(text=f"{status_df.total.sum()}<br><span style='font-size:13px'>Today</span>",
                                            x=.5,y=.5,showarrow=False,font_size=23)])
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
        st.markdown('</div>',unsafe_allow_html=True)

    left,right = st.columns([1.7,1])
    with left:
        st.markdown('<div class="panel"><h3>Today\'s Appointments</h3>',unsafe_allow_html=True)
        ap = query_df("""SELECT patient_name AS Patient,doctor_name AS Doctor,department AS Department,
                         appointment_time AS Time,status AS Status FROM appointments
                         WHERE appointment_date=? ORDER BY appointment_time LIMIT 8""",(date.today().isoformat(),))
        show_table(ap,300)
        st.markdown('</div>',unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel"><h3>Quick Actions</h3>',unsafe_allow_html=True)
        q1,q2=st.columns(2)
        with q1:
            if st.button("➕ Add Patient",use_container_width=True): st.session_state.quick_page="Patients"
            if st.button("🛏️ Manage Beds",use_container_width=True): st.session_state.quick_page="Ward & Beds"
        with q2:
            if st.button("🗓️ Book Appointment",use_container_width=True): st.session_state.quick_page="Appointments"
            if st.button("💊 Pharmacy Stock",use_container_width=True): st.session_state.quick_page="Pharmacy"
        st.markdown('</div>',unsafe_allow_html=True)
        if "quick_page" in st.session_state:
            st.info(f"Select **{st.session_state.quick_page}** from the sidebar to continue.")

# ---------- Patients ----------
elif page == "Patients":
    heading("Patient Management","Register, search and manage patient records.")
    with st.expander("➕ Register New Patient",expanded=True):
        with st.form("patient_form",clear_on_submit=True):
            a,b,c=st.columns(3)
            name=a.text_input("Full name *")
            age=b.number_input("Age",0,120,25)
            gender=c.selectbox("Gender",["Male","Female","Other"])
            d,e,f=st.columns(3)
            phone=d.text_input("Phone")
            blood=e.selectbox("Blood group",["Unknown","A+","A-","B+","B-","O+","O-","AB+","AB-"])
            address=f.text_input("Address")
            if st.form_submit_button("Save Patient"):
                if name.strip():
                    execute("INSERT INTO patients(name,age,gender,phone,blood_group,address,registered_on) VALUES(?,?,?,?,?,?,?)",
                            (name.strip(),int(age),gender,phone,blood,address,date.today().isoformat()))
                    st.success("Patient registered successfully."); st.rerun()
                else: st.error("Patient name is required.")
    patients=query_df("SELECT id,name,age,gender,phone,blood_group,address,registered_on,status FROM patients ORDER BY id DESC")
    term=st.text_input("Search patients",key="patient_search")
    if term: patients=patients[patients.astype(str).apply(lambda col: col.str.contains(term,case=False)).any(axis=1)]
    show_table(patients.head(500))
    csv_download(patients,"patients.csv")
    with st.expander("✏️ Update or delete a patient"):
        pid=st.number_input("Patient ID",min_value=1,step=1,key="patient_id")
        selected=query_df("SELECT * FROM patients WHERE id=?",(pid,))
        if not selected.empty:
            row=selected.iloc[0]
            with st.form("edit_patient"):
                new_name=st.text_input("Name",str(row["name"]))
                new_phone=st.text_input("Phone",str(row["phone"] or ""))
                new_status=st.selectbox("Status",["Active","Inactive"],index=0 if row["status"]=="Active" else 1)
                x,y=st.columns(2)
                save=x.form_submit_button("Update")
                delete=y.form_submit_button("Delete")
                if save:
                    execute("UPDATE patients SET name=?,phone=?,status=? WHERE id=?",(new_name,new_phone,new_status,int(pid)))
                    st.success("Patient updated."); st.rerun()
                if delete:
                    execute("DELETE FROM patients WHERE id=?",(int(pid),)); st.warning("Patient deleted."); st.rerun()

# ---------- Appointments ----------
elif page == "Appointments":
    heading("Appointment Management","Schedule and track patient appointments.")
    patient_names=query_df("SELECT name FROM patients ORDER BY name LIMIT 500")["name"].tolist()
    doctor_names=query_df("SELECT name FROM doctors WHERE status='Active' ORDER BY name")["name"].tolist()
    with st.expander("➕ Book New Appointment",expanded=True):
        with st.form("appointment_form",clear_on_submit=True):
            a,b=st.columns(2)
            patient=a.selectbox("Patient",patient_names if patient_names else ["Add a patient first"])
            doctor=b.selectbox("Doctor",doctor_names if doctor_names else ["Add a doctor first"])
            c,d,e=st.columns(3)
            dept=c.selectbox("Department",DEPARTMENTS)
            ap_date=d.date_input("Appointment date",date.today())
            ap_time=e.time_input("Appointment time")
            status=st.selectbox("Status",["Scheduled","In Progress","Completed","Cancelled"])
            notes=st.text_input("Notes")
            if st.form_submit_button("Book Appointment"):
                execute("""INSERT INTO appointments(patient_name,doctor_name,department,appointment_date,appointment_time,status,notes)
                            VALUES(?,?,?,?,?,?,?)""",(patient,doctor,dept,ap_date.isoformat(),ap_time.strftime("%H:%M"),status,notes))
                st.success("Appointment booked."); st.rerun()
    ap=query_df("SELECT id,patient_name,doctor_name,department,appointment_date,appointment_time,status,notes FROM appointments ORDER BY appointment_date DESC,appointment_time")
    show_table(ap.head(500)); csv_download(ap,"appointments.csv")
    with st.expander("Update appointment status"):
        apid=st.number_input("Appointment ID",min_value=1,step=1,key="apid")
        new_status=st.selectbox("New status",["Scheduled","In Progress","Completed","Cancelled"],key="apstatus")
        if st.button("Update Appointment"):
            execute("UPDATE appointments SET status=? WHERE id=?",(new_status,int(apid)))
            st.success("Appointment status updated."); st.rerun()

# ---------- Doctors ----------
elif page == "Doctors":
    heading("Doctor Management","Maintain doctor profiles and availability.")
    with st.form("doctor_form",clear_on_submit=True):
        a,b=st.columns(2); name=a.text_input("Doctor name *"); specialization=b.text_input("Specialization")
        c,d,e=st.columns(3); dept=c.selectbox("Department",DEPARTMENTS); phone=d.text_input("Phone"); email=e.text_input("Email")
        if st.form_submit_button("Add Doctor"):
            if name.strip():
                execute("INSERT INTO doctors(name,specialization,department,phone,email) VALUES(?,?,?,?,?)",
                        (name,specialization,dept,phone,email)); st.success("Doctor added."); st.rerun()
            else: st.error("Doctor name is required.")
    doctors=query_df("SELECT id,name,specialization,department,phone,email,status FROM doctors ORDER BY name")
    show_table(doctors); csv_download(doctors,"doctors.csv")
    with st.expander("Change doctor status"):
        did=st.number_input("Doctor ID",min_value=1,step=1,key="did")
        ds=st.selectbox("Status",["Active","Inactive"],key="doctorstatus")
        if st.button("Save Doctor Status"):
            execute("UPDATE doctors SET status=? WHERE id=?",(ds,int(did))); st.success("Updated."); st.rerun()

# ---------- Departments ----------
elif page == "Departments":
    heading("Department Management","Hospital departments and contact information.")
    with st.form("dept_form",clear_on_submit=True):
        a,b,c=st.columns(3); dn=a.text_input("Department name"); head=b.text_input("Department head"); loc=c.text_input("Location")
        phone=st.text_input("Contact phone")
        if st.form_submit_button("Add Department"):
            if dn.strip():
                try:
                    execute("INSERT INTO departments(name,head,location,phone) VALUES(?,?,?,?)",(dn,head,loc,phone))
                    st.success("Department added."); st.rerun()
                except sqlite3.IntegrityError: st.error("This department already exists.")
    depts=query_df("SELECT * FROM departments ORDER BY name"); show_table(depts)

# ---------- Ward & Beds ----------
elif page == "Ward & Beds":
    heading("Ward & Bed Management","Track occupancy and allocate available beds.")
    bedstats=query_df("SELECT status,COUNT(*) total FROM beds GROUP BY status")
    a,b,c=st.columns(3)
    a.metric("Total Beds",int(bedstats.total.sum()) if not bedstats.empty else 0)
    b.metric("Occupied",int(bedstats.loc[bedstats.status=="Occupied","total"].sum()) if not bedstats.empty else 0)
    c.metric("Available",int(bedstats.loc[bedstats.status=="Available","total"].sum()) if not bedstats.empty else 0)
    with st.expander("➕ Add Bed"):
        with st.form("bed_form"):
            x,y,z=st.columns(3); bn=x.text_input("Bed number"); ward=y.text_input("Ward"); bt=z.selectbox("Bed type",["Standard","ICU","Private"])
            if st.form_submit_button("Add Bed"):
                try:
                    execute("INSERT INTO beds(bed_number,ward,bed_type) VALUES(?,?,?)",(bn,ward,bt)); st.success("Bed added."); st.rerun()
                except sqlite3.IntegrityError: st.error("Bed number already exists.")
    beds=query_df("SELECT * FROM beds ORDER BY ward,bed_number"); show_table(beds)
    with st.expander("Allocate or release bed"):
        bid=st.number_input("Bed record ID",min_value=1,step=1,key="bid")
        bs=st.selectbox("Bed status",["Available","Occupied"])
        pname=st.text_input("Patient name (when occupied)")
        if st.button("Update Bed"):
            execute("UPDATE beds SET status=?,patient_name=? WHERE id=?",(bs,pname if bs=="Occupied" else None,int(bid)))
            st.success("Bed updated."); st.rerun()

# ---------- Billing ----------
elif page == "Billing":
    heading("Billing & Payments","Create bills and track outstanding balances.")
    names=query_df("SELECT name FROM patients ORDER BY name LIMIT 500")["name"].tolist()
    with st.form("bill_form",clear_on_submit=True):
        a,b=st.columns(2); patient=a.selectbox("Patient",names if names else ["No patients"]); desc=b.text_input("Description")
        c,d=st.columns(2); amount=c.number_input("Bill amount",min_value=0.0,step=100.0); paid=d.number_input("Amount paid",min_value=0.0,step=100.0)
        if st.form_submit_button("Create Bill"):
            execute("INSERT INTO bills(patient_name,description,amount,paid,bill_date,status) VALUES(?,?,?,?,?,?)",
                    (patient,desc,amount,paid,date.today().isoformat(),"Paid" if paid>=amount else "Unpaid"))
            st.success("Bill created."); st.rerun()
    bills=query_df("SELECT * FROM bills ORDER BY id DESC"); show_table(bills)
    if not bills.empty:
        st.metric("Total billed",f"Rs {bills.amount.sum():,.2f}")
        st.metric("Outstanding",f"Rs {(bills.amount-bills.paid).clip(lower=0).sum():,.2f}")
    csv_download(bills,"billing.csv")

# ---------- Pharmacy ----------
elif page == "Pharmacy":
    heading("Pharmacy & Medicine Stock","Manage medicine quantities, prices and expiry dates.")
    with st.form("medicine_form",clear_on_submit=True):
        a,b,c=st.columns(3); mn=a.text_input("Medicine name"); cat=b.text_input("Category"); qty=c.number_input("Quantity",0,100000,0)
        d,e,f=st.columns(3); price=d.number_input("Unit price (Rs)",0.0,1000000.0,0.0); expiry=e.date_input("Expiry date"); supplier=f.text_input("Supplier")
        if st.form_submit_button("Add Medicine"):
            if mn.strip():
                execute("INSERT INTO medicines(name,category,quantity,unit_price,expiry_date,supplier) VALUES(?,?,?,?,?,?)",
                        (mn,cat,int(qty),price,expiry.isoformat(),supplier)); st.success("Medicine added."); st.rerun()
            else: st.error("Medicine name is required.")
    meds=query_df("SELECT * FROM medicines ORDER BY name"); show_table(meds)
    if not meds.empty:
        low=meds[meds.quantity<50]
        if not low.empty: st.warning(f"{len(low)} medicine item(s) have stock below 50.")
    csv_download(meds,"pharmacy_stock.csv")

# ---------- Lab Reports ----------
elif page == "Lab Reports":
    heading("Laboratory Reports","Record test results and report status.")
    names=query_df("SELECT name FROM patients ORDER BY name LIMIT 500")["name"].tolist()
    with st.form("lab_form",clear_on_submit=True):
        a,b=st.columns(2); patient=a.selectbox("Patient",names if names else ["No patients"]); test=b.text_input("Test name")
        result=st.text_area("Result / Findings"); status=st.selectbox("Status",["Pending","Completed","Reviewed"])
        if st.form_submit_button("Save Lab Report"):
            execute("INSERT INTO lab_reports(patient_name,test_name,result,report_date,status) VALUES(?,?,?,?,?)",
                    (patient,test,result,date.today().isoformat(),status)); st.success("Lab report saved."); st.rerun()
    labs=query_df("SELECT * FROM lab_reports ORDER BY id DESC"); show_table(labs); csv_download(labs,"lab_reports.csv")

# ---------- Inventory ----------
elif page == "Inventory":
    heading("Hospital Inventory","Track medical equipment and consumable supplies.")
    with st.form("inventory_form",clear_on_submit=True):
        a,b,c=st.columns(3); item=a.text_input("Item name"); cat=b.text_input("Category"); qty=c.number_input("Quantity",0,100000,0)
        d,e=st.columns(2); unit=d.text_input("Unit", "Units"); loc=e.text_input("Storage location")
        if st.form_submit_button("Add Inventory Item"):
            if item.strip():
                execute("INSERT INTO inventory(item_name,category,quantity,unit,location) VALUES(?,?,?,?,?)",(item,cat,int(qty),unit,loc))
                st.success("Inventory item added."); st.rerun()
            else: st.error("Item name is required.")
    inv=query_df("SELECT * FROM inventory ORDER BY item_name"); show_table(inv); csv_download(inv,"inventory.csv")

# ---------- Staff ----------
elif page == "Staff":
    heading("Staff Management","Maintain hospital employee records.")
    with st.form("staff_form",clear_on_submit=True):
        a,b,c=st.columns(3); name=a.text_input("Staff name"); role=b.text_input("Role / Designation"); dept=c.selectbox("Department",DEPARTMENTS)
        d,e=st.columns(2); phone=d.text_input("Phone"); shift=e.selectbox("Shift",["Morning","Evening","Night","Rotational"])
        if st.form_submit_button("Add Staff"):
            if name.strip():
                execute("INSERT INTO staff(name,role,department,phone,shift) VALUES(?,?,?,?,?)",(name,role,dept,phone,shift))
                st.success("Staff record added."); st.rerun()
            else: st.error("Staff name is required.")
    staff=query_df("SELECT * FROM staff ORDER BY name"); show_table(staff); csv_download(staff,"staff.csv")

# ---------- Reports ----------
elif page == "Reports":
    heading("Hospital Reports","Download operational data and review summary indicators.")
    p=query_df("SELECT COUNT(*) total FROM patients").iloc[0]["total"]
    d=query_df("SELECT COUNT(*) total FROM doctors").iloc[0]["total"]
    a=query_df("SELECT COUNT(*) total FROM appointments").iloc[0]["total"]
    b=query_df("SELECT COUNT(*) total FROM bills").iloc[0]["total"]
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Patients",f"{p:,}"); c2.metric("Doctors",d); c3.metric("Appointments",a); c4.metric("Bills",b)
    report_type=st.selectbox("Choose report",["Patients","Appointments","Doctors","Beds","Billing","Pharmacy","Lab Reports","Inventory","Staff"])
    table_map={"Patients":"patients","Appointments":"appointments","Doctors":"doctors","Beds":"beds","Billing":"bills",
               "Pharmacy":"medicines","Lab Reports":"lab_reports","Inventory":"inventory","Staff":"staff"}
    report=query_df(f"SELECT * FROM {table_map[report_type]}")
    show_table(report); csv_download(report,f"{report_type.lower().replace(' ','_')}_report.csv")

# ---------- Settings ----------
elif page == "Settings":
    heading("System Settings","Configure the hospital identity shown in the portal.")
    current=query_df("SELECT key,value FROM settings")
    settings=dict(zip(current.key,current.value)) if not current.empty else {}
    with st.form("settings_form"):
        hospital=st.text_input("Hospital name",settings.get("hospital_name","Hospital Management System"))
        address=st.text_input("Hospital address",settings.get("address",""))
        phone=st.text_input("Contact number",settings.get("phone",""))
        email=st.text_input("Email",settings.get("email",""))
        if st.form_submit_button("Save Settings"):
            for k,v in [("hospital_name",hospital),("address",address),("phone",phone),("email",email)]:
                execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(k,v))
            st.success("Settings saved.")
    st.markdown("---")
    st.warning("This is a demonstration application. Before using real patient information, add authentication, role-based access, audit logs, backups, encryption, and a persistent production database.")
    if st.button("Download SQLite database"):
        with open(DB_PATH,"rb") as f:
            st.download_button("⬇️ Download hospital.db",f,file_name="hospital.db",mime="application/x-sqlite3")

st.markdown("<hr><div style='text-align:center;color:#b7c9df;font-size:12px'>Hospital Management System • Streamlit + Python + SQLite</div>",unsafe_allow_html=True)
