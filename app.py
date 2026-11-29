import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import os
import base64
from PIL import Image
import io
import time

# --- Page Config ---
st.set_page_config(page_title="UGC IT Dashboard", layout="wide", page_icon="📊")

# --- Folders ---
assets_dir = 'assets'
db_dir = 'database'
if not os.path.exists(assets_dir): os.makedirs(assets_dir)
if not os.path.exists(db_dir): os.makedirs(db_dir)

saved_logo_path = os.path.join(assets_dir, "profile_pic.png")

def get_base64_image(image_path):
    try:
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    except Exception: return None

# --- Database Setup & Migration ---
DB_PATH = os.path.join(db_dir, 'store_data.db')
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
c = conn.cursor()

c.execute('''CREATE TABLE IF NOT EXISTS tasks 
             (id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT, store_id TEXT, 
              issue TEXT, priority TEXT, status TEXT, created_at TEXT, 
              completed_at TEXT, assigned_to TEXT, notes TEXT)''')

try:
    c.execute("ALTER TABLE tasks ADD COLUMN assigned_to TEXT DEFAULT 'Unassigned'")
    conn.commit()
except: pass

try:
    c.execute("ALTER TABLE tasks ADD COLUMN notes TEXT DEFAULT ''")
    conn.commit()
except: pass

c.execute('''CREATE TABLE IF NOT EXISTS staff (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)''')
conn.commit()

# --- Backend Functions ---
def add_task(user_name, issue, priority):
    now = datetime.now().strftime("%I:%M %p | %d %b %Y")
    c.execute("SELECT MAX(id) FROM tasks")
    res = c.fetchone()[0]
    next_id = 101 if res is None else res + 101
    token = f"TOKEN-{next_id}" 
    c.execute('INSERT INTO tasks (token, store_id, issue, priority, status, created_at, completed_at, assigned_to, notes) VALUES (?,?,?,?,?,?,?,?,?)', 
              (token, user_name, issue, priority, 'Pending', now, "-", "Unassigned", ""))
    conn.commit()

def update_task(task_id, assigned_to, priority, status=None):
    if status:
        c.execute('UPDATE tasks SET assigned_to = ?, priority = ?, status = ? WHERE id = ?', (assigned_to, priority, status, task_id))
    else:
        c.execute('UPDATE tasks SET assigned_to = ?, priority = ? WHERE id = ?', (assigned_to, priority, task_id))
    conn.commit()

def mark_as_complete(task_id, note):
    now = datetime.now().strftime("%I:%M %p | %d %b %Y")
    c.execute('UPDATE tasks SET status = "Completed", completed_at = ?, notes = ? WHERE id = ?', (now, note, task_id))
    conn.commit()

def recall_task(task_id):
    c.execute('UPDATE tasks SET status = "Pending", completed_at = "-", notes = notes || " (Recalled)" WHERE id = ?', (task_id,))
    conn.commit()

def get_staff_list():
    c.execute('SELECT name FROM staff')
    return [row[0] for row in c.fetchall()]


def delete_staff(name):
    c.execute('DELETE FROM staff WHERE name = ?', (name,))
    conn.commit()

# --- UI Styles & Custom CSS ---
st.markdown("""
    <style>
    .pending-card { background-color: #ffffff; padding: 20px; border-radius: 10px; border-left: 8px solid #ff4b4b; box-shadow: 2px 2px 8px rgba(0,0,0,0.1); margin-bottom: 15px; }
    .progress-card { background-color: #fff9e6; padding: 20px; border-radius: 10px; border-left: 8px solid #f39c12; box-shadow: 2px 2px 8px rgba(0,0,0,0.1); margin-bottom: 15px; }
    .completed-card { background-color: #f0fff0; padding: 15px; border-radius: 10px; border-left: 8px solid #2e7d32; margin-bottom: 10px; box-shadow: 2px 2px 5px rgba(0,0,0,0.05); }
    .token-badge { background-color: #e9ecef; padding: 3px 10px; border-radius: 5px; font-weight: bold; font-family: monospace; color: #007bff; }
    
    div[data-testid="stHorizontalBlock"] > div:nth-child(2) { text-align: right; }
    .stRadio [data-testid="stWidgetLabel"] { display: none; }
    .stRadio div[role="radiogroup"] { flex-direction: row !important; justify-content: flex-end; gap: 10px; }
    </style>
    """, unsafe_allow_html=True)

# --- Watermark ---
base64_img = get_base64_image(saved_logo_path)
if base64_img:
    st.markdown(f"""
    <style>
    [data-testid="stAppViewContainer"] {{
        background-image: linear-gradient(rgba(255,255,255,0.92), rgba(255,255,255,0.92)), 
        url("data:image/png;base64,{base64_img}");
        background-repeat: no-repeat; background-position: center;
        background-attachment: fixed; background-size: 500px;
    }}
    </style>
    """, unsafe_allow_html=True)

# --- Sidebar: Task Creation ---
with st.sidebar.form(key='task_form', clear_on_submit=True):
    st.header("🆕 Create Issue")
    st_user = st.text_input("User Name")
    st_issue = st.text_area("Issue Description")
    st_priority = st.selectbox("Priority", ["Low", "Medium", "High"], index=1)
    if st.form_submit_button("🚀 Submit Task"):
        if st_user and st_issue:
            add_task(st_user, st_issue, st_priority)
            st.success("Task Created!")
            st.rerun()

# --- Top Header & Right-Side Navigation ---
header_col, nav_col = st.columns([2, 1])
with header_col:
    st.title("🏬 UGC IT Operations")
with nav_col:
    page_mode = st.radio("Navigation", ["📊 Dashboard", "⚙️ Admin"], horizontal=True, label_visibility="collapsed")

st.markdown("---")

# --- Content Logic ---
if page_mode == "⚙️ Admin":
    st.header("🛠️ System Administration")
    
    col_logo, col_staff = st.columns(2)
    with col_logo:
        st.subheader("🖼️ Update Logo")
        uploaded_file = st.file_uploader("Upload New Logo", type=["png", "jpg", "jpeg"])
        if uploaded_file is not None:
            img = Image.open(uploaded_file)
            img.save(saved_logo_path)
            st.success("Logo Updated!")
            time.sleep(1); st.rerun()
    
    with col_staff:
        st.subheader("👥 Support Team")
        new_staff_name = st.text_input("Add New Member")
        if st.button("➕ Add"):
            if new_staff_name:
                c.execute('INSERT INTO staff (name) VALUES (?)', (new_staff_name,))
                conn.commit()
                st.success("Added!"); time.sleep(1); st.rerun()
        
        staff_list = get_staff_list()
        if staff_list:
            staff_to_del = st.selectbox("Remove Member", ["Select..."] + staff_list)
            if st.button("🗑️ Remove"):
                if staff_to_del != "Select...":
                    delete_staff(staff_to_del)
                    st.warning("Removed!"); time.sleep(1); st.rerun()

    st.markdown("---")
    st.subheader("📅 Data Reports")
    c_d1, c_d2, c_d3 = st.columns([1, 1, 1])
    with c_d1: s_date = st.date_input("From Date", datetime.now())
    with c_d2: e_date = st.date_input("To Date", datetime.now())
    
    df_all = pd.read_sql_query("SELECT * FROM tasks", conn)
    def parse_date(date_str):
        try:
            date_part = date_str.split('|')[-1].strip()
            return datetime.strptime(date_part, "%d %b %Y").date()
        except: return None
    df_all['temp_date'] = df_all['created_at'].apply(parse_date)
    filtered_df = df_all[(df_all['temp_date'] >= s_date) & (df_all['temp_date'] <= e_date)]

    if not filtered_df.empty:
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            workbook = writer.book
            
            # Header Title Style (Dark Background)
            title_fmt = workbook.add_format({
                'bold': True, 'font_size': 18, 'font_color': 'white', 
                'bg_color': '#1a202c', 'align': 'center', 'valign': 'vcenter', 'border': 1
            })
            # Column Header Style
            header_fmt = workbook.add_format({
                'bold': True, 'bg_color': '#cbd5e0', 'border': 1, 
                'align': 'center', 'valign': 'vcenter'
            })
            # Cell Data Style
            data_fmt = workbook.add_format({
                'border': 1, 'align': 'center', 'valign': 'vcenter'
            })

            sheets = [("Pending Issues", ['Pending', 'In Progress']), ("Solved Issues", ['Completed'])]

            for sheet_name, s_status in sheets:
                worksheet = workbook.add_worksheet(sheet_name)
                sheet_df = filtered_df[filtered_df['status'].isin(s_status)].sort_values(by='id', ascending=False)
                
                # Header Title (Note Column যুক্ত হওয়ায় J পর্যন্ত মার্জ করা হয়েছে)
                worksheet.merge_range('A1:J1', f'UGC IT OPERATIONS REPORT - {sheet_name.upper()}', title_fmt)
                worksheet.set_row(0, 35)

                # Column Headers (Work Note কলাম সহ)
                headers = ['S/N', 'Token', 'User Name', 'Issue', 'Priority', 'Assigned To', 'Reported Time', 'Finished Time', 'Status', 'Work Note']
                for col_num, header in enumerate(headers):
                    worksheet.write(1, col_num, header, header_fmt)
                worksheet.set_row(1, 20)

                # Write Data
                for row_num, (idx, row) in enumerate(sheet_df.iterrows()):
                    r = row_num + 2
                    worksheet.write(r, 0, row_num + 1, data_fmt)
                    worksheet.write(r, 1, str(row['token']), data_fmt)
                    worksheet.write(r, 2, str(row['store_id']), data_fmt)
                    worksheet.write(r, 3, str(row['issue']), data_fmt)
                    worksheet.write(r, 4, str(row['priority']), data_fmt)
                    worksheet.write(r, 5, str(row['assigned_to']), data_fmt)
                    worksheet.write(r, 6, str(row['created_at']), data_fmt)
                    worksheet.write(r, 7, str(row['completed_at']), data_fmt)
                    worksheet.write(r, 8, str(row['status']), data_fmt)
                    worksheet.write(r, 9, str(row['notes']), data_fmt) # নোট কলাম

                # Column Widths
                worksheet.set_column('A:A', 5)
                worksheet.set_column('B:B', 15)
                worksheet.set_column('C:C', 18)
                worksheet.set_column('D:D', 35)
                worksheet.set_column('E:I', 18)
                worksheet.set_column('J:J', 30) # নোট এর জন্য একটু বেশি জায়গা

        with c_d3:
            st.write(""); st.write("")
            st.download_button("📥 Download Excel Report", output.getvalue(), f"UGC_IT_Report_{s_date}.xlsx", use_container_width=True)

else:
    # --- Dashboard Mode ---
    @st.fragment(run_every=1)
    def show_dashboard():
        df = pd.read_sql_query("SELECT * FROM tasks", conn)
        df = df.fillna("-")
        staff_list_active = get_staff_list()
        col_left, col_right = st.columns([1.3, 0.7])

        with col_left:
            st.subheader("🛠️ Active Support Queue")
            active_df = df[df['status'].isin(['Pending', 'In Progress'])].sort_values(by='id', ascending=False)
            if active_df.empty: st.info("Everything is up to date!")
            
            for _, row in active_df.iterrows():
                card_type = "progress-card" if row['status'] == 'In Progress' else "pending-card"
                with st.container():
                    st.markdown(f"""<div class="{card_type}">
                        <span style="float:right;" class="token-badge">{row['token']}</span>
                        <h3 style="margin:0; color:black;">👤 {row['store_id']}</h3>
                        <p style="color:black; margin:5px 0;"><b>Issue:</b> {row['issue']}<br>
                        <b>Status:</b> {row['status']} | <b>Assigned:</b> {row['assigned_to']}</p>
                        <small style="color:gray;">📅 {row['created_at']}</small></div>""", unsafe_allow_html=True)
                    
                    c1, c2, c3, c4 = st.columns([1, 1, 0.8, 1.5])
                    with c1:
                        opts = ["Unassigned"] + staff_list_active
                        idx = opts.index(row['assigned_to']) if row['assigned_to'] in opts else 0
                        new_staff = st.selectbox("Assign", opts, index=idx, key=f"s{row['id']}")
                    with c2:
                        p_opts = ["Low", "Medium", "High"]
                        p_idx = p_opts.index(row['priority']) if row['priority'] in p_opts else 1
                        new_p = st.selectbox("Priority", p_opts, index=p_idx, key=f"p{row['id']}")
                    with c3:
                        st.write("")
                        if st.button("💾 Save", key=f"sv{row['id']}"):
                            update_task(row['id'], new_staff, new_p); st.rerun()
                    with c4:
                        if row['status'] == 'Pending':
                            st.write("")
                            if st.button("🚀 Accept", key=f"ac{row['id']}", use_container_width=True):
                                update_task(row['id'], new_staff, new_p, "In Progress"); st.rerun()
                        else:
                            note_input = st.text_input("Work Note...", key=f"nt{row['id']}")
                            if st.button("✅ Done", key=f"dn{row['id']}", use_container_width=True):
                                mark_as_complete(row['id'], note_input); st.rerun()
                    st.markdown("---")

        with col_right:
            st.subheader("🟢 Solved")
            done_df = df[df['status'] == 'Completed'].sort_values(by='id', ascending=False)
            for _, row in done_df.head(15).iterrows():
                with st.container():
                    st.markdown(f"""<div class="completed-card">
                        <span style="float:right;" class="token-badge">{row['token']}</span>
                        <b style="color:black;">User: {row['store_id']}</b><br>
                        <small style="color:#444;">By: {row['assigned_to']}</small><br>
                        {f'<small style="color:#555;"><b>Note:</b> {row["notes"]}</small><br>' if row["notes"] != "-" else ""}
                        <small style="color:green;">✅ {row['completed_at']}</small></div>""", unsafe_allow_html=True)
                    if st.button(f"Recall ↩️ {row['token']}", key=f"rec{row['id']}"):
                        recall_task(row['id']); st.rerun()

    show_dashboard()