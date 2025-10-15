import os
import sys
import subprocess

# List of required packages
required_packages = [
    "streamlit",
    "pandas",
    "numpy",
    "plotly",
    "xlsxwriter",
    "gspread",
    "oauth2client"
]

# Install any that are missing
for package in required_packages:
    try:
        __import__(package)
    except ImportError:
        print(f"Installing missing package: {package}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
 # app.py
import streamlit as st
import pandas as pd
import numpy as np
import datetime as dt
import plotly.express as px
from io import BytesIO
import warnings
warnings.filterwarnings("ignore", category=UserWarning, message=".*PyArrow.*")


# Optional Google Sheets support
try:
    import gspread
    from oauth2client.service_account import ServiceAccountCredentials
    GS_AVAILABLE = True
except Exception:
    GS_AVAILABLE = False

st.set_page_config(page_title="Baboon Budget - Smart Insights", layout="wide")

st.title("Baboon Budget Safaris — Smart Business Insights")
st.caption("Bookings, revenue and destination trends — live dashboard")

# ---------- Utils ----------
@st.cache_data
def load_from_csv(path_or_buffer):
    df = pd.read_csv(path_or_buffer, parse_dates=['booking_date'])
    return df

def generate_dummy_data(n=200):
    rng = pd.date_range(end=dt.date.today(), periods=180).to_pydatetime().tolist()
    tours = [
        "3 Days Masai Mara Camping",
        "4 Days Masai Mara Lake Nakuru",
        "5 Days Masai Mara Lake Naivasha",
        "6 Days Masai Mara Amboseli",
        "Diani Beach Day Tour"
    ]
    destinations = ["Masai Mara", "Lake Nakuru", "Naivasha", "Amboseli", "Diani Beach"]
    rows = []
    for i in range(n):
        d = np.random.choice(rng)
        tour = np.random.choice(tours)
        dest = destinations[tours.index(tour)]
        num = np.random.choice([1,2,3,4,5,6])
        ppp = float(np.random.choice([80,100,120,150,200,250]) * 1.0)
        total = num*ppp
        status = np.random.choice(["booked","paid","cancelled"], p=[0.6,0.35,0.05])
        lat = -1.3 + np.random.normal(0, 0.5)  # Kenya-ish
        lon = 36.8 + np.random.normal(0, 0.5)
        rows.append({
            "booking_id": f"B{1000+i}",
            "booking_date": d,
            "customer_name": f"Client {i}",
            "email": f"client{i}@example.com",
            "phone": f"+2547{np.random.randint(10000000,99999999)}",
            "tour_package": tour,
            "destination": dest,
            "num_people": num,
            "price_per_person": ppp,
            "total_price": total,
            "status": status,
            "pickup_lat": lat,
            "pickup_lon": lon,
            "notes": ""
        })
    df = pd.DataFrame(rows)
    df['booking_date'] = pd.to_datetime(df['booking_date']).dt.date
    return df

# ---------- Data Loading ----------
st.sidebar.header("Data Source")
data_source = st.sidebar.radio("Load bookings from:", ("Google Sheets (recommended)", "Upload CSV / Use dummy data"))

df = None

if data_source == "Google Sheets (recommended)":
    if not GS_AVAILABLE:
        st.sidebar.error("gspread/oauth not installed. Use 'pip install gspread oauth2client' or switch to CSV/dummy.")
    else:
        st.sidebar.write("Provide Google Service Account JSON and Sheet URL / name.")
        creds_file = st.sidebar.file_uploader("Service account JSON", type=["json"])
        sheet_url = st.sidebar.text_input("Google Sheet URL or name")
        if creds_file and sheet_url:
            try:
                scope = ['https://spreadsheets.google.com/feeds','https://www.googleapis.com/auth/drive']
                creds = ServiceAccountCredentials.from_json_keyfile_dict(st.session_state.get("gcred_json") or creds_file.getvalue(), scope)
                client = gspread.authorize(creds)
                # Open by URL or name
                try:
                    sh = client.open_by_url(sheet_url)
                except Exception:
                    sh = client.open(sheet_url)
                ws = sh.sheet1
                data = ws.get_all_records()
                df = pd.DataFrame(data)
                if 'booking_date' in df.columns:
                    df['booking_date'] = pd.to_datetime(df['booking_date']).dt.date
            except Exception as e:
                st.sidebar.error(f"Failed to load sheet: {e}")
else:
    uploaded = st.sidebar.file_uploader("Upload bookings CSV", type=["csv"])
    use_dummy = st.sidebar.checkbox("Or: use dummy generated data", value=True)
    if uploaded:
        df = load_from_csv(uploaded)
    elif use_dummy:
        df = generate_dummy_data(300)

if df is None:
    st.info("No data loaded yet. Use the sidebar to load a Google Sheet or upload a CSV / generate dummy data.")
    st.stop()

# ---------- Preprocess ----------
df['booking_date'] = pd.to_datetime(df['booking_date'])
df['month'] = df['booking_date'].dt.to_period('M').dt.to_timestamp()
df['year'] = df['booking_date'].dt.year
df['total_price'] = pd.to_numeric(df['total_price'], errors='coerce').fillna(0)
df['num_people'] = pd.to_numeric(df['num_people'], errors='coerce').fillna(1)

# Filters
st.sidebar.header("Filters")
min_date = df['booking_date'].min().date()
max_date = df['booking_date'].max().date()
date_range = st.sidebar.date_input("Booking date range", [min_date, max_date], min_value=min_date, max_value=max_date)
dest_filter = st.sidebar.multiselect("Destination", options=sorted(df['destination'].unique()), default=sorted(df['destination'].unique()))
status_filter = st.sidebar.multiselect("Status", options=sorted(df['status'].unique()), default=sorted(df['status'].unique()))

mask = (
    (df['booking_date'] >= pd.to_datetime(date_range[0])) &
    (df['booking_date'] <= pd.to_datetime(date_range[1])) &
    (df['destination'].isin(dest_filter)) &
    (df['status'].isin(status_filter))
)
df_f = df.loc[mask].copy()

# ---------- KPIs ----------
total_bookings = len(df_f)
total_revenue = df_f.loc[df_f['status']=="paid", 'total_price'].sum()
avg_price = df_f['total_price'].mean() if total_bookings>0 else 0
paid_pct = (df_f['status']=="paid").sum() / (total_bookings or 1)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Bookings (filtered)", total_bookings)
k2.metric("Revenue (paid)", f"${total_revenue:,.2f}")
k3.metric("Avg booking value", f"${avg_price:,.2f}")
k4.metric("Paid %", f"{paid_pct*100:.1f}%")

# ---------- Trends ----------
st.subheader("Bookings & Revenue over time")
agg = df_f.groupby('month').agg(bookings=('booking_id','count'), revenue=('total_price', 'sum')).reset_index()
fig = px.line(agg, x='month', y=['bookings','revenue'], labels={'value':'Amount','month':'Month'}, title="Monthly bookings & revenue")
st.plotly_chart(fig, use_container_width=True)

# ---------- Top Destinations ----------
st.subheader("Top destinations")
dest_agg = df_f.groupby('destination').agg(bookings=('booking_id','count'), revenue=('total_price','sum')).reset_index().sort_values('bookings', ascending=False)
fig2 = px.bar(dest_agg, x='destination', y='bookings', title="Bookings per destination", text='bookings')
st.plotly_chart(fig2, use_container_width=True)

# Click to show revenue table
with st.expander("Destination revenue details"):
    st.dataframe(dest_agg)

# ---------- Map ----------
if 'pickup_lat' in df_f.columns and 'pickup_lon' in df_f.columns:
    st.subheader("Pickup / Client locations")
    map_df = df_f[['pickup_lat', 'pickup_lon', 'destination', 'booking_date', 'total_price']].dropna()
    if not map_df.empty:
        st.map(map_df.rename(columns={'pickup_lat':'lat','pickup_lon':'lon'})[['lat','lon']])
    else:
        st.info("No geolocation data available in loaded bookings.")
else:
    st.info("Add 'pickup_lat' and 'pickup_lon' columns to show a map of client pickup locations.")

# ---------- Bookings table and export ----------
st.subheader("Bookings (filtered)")
st.dataframe(df_f.sort_values('booking_date', ascending=False).reset_index(drop=True))

def to_excel_bytes(df_):
    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_.to_excel(writer, index=False, sheet_name='bookings')
    processed_data = output.getvalue()
    return processed_data


st.download_button("Download filtered bookings (Excel)", data=to_excel_bytes(df_f), file_name="bookings_filtered.xlsx")

# ---------- Admin: Add booking (simple) ----------
with st.expander("Add a booking (manual)"):
    st.write("Quick add test bookings (this will only add to session memory).")
    c1, c2 = st.columns(2)
    with c1:
        bdate = st.date_input("Booking date", value=dt.date.today())
        name = st.text_input("Customer name")
        tour = st.selectbox("Tour package", options=sorted(df['tour_package'].unique()))
    with c2:
        nump = st.number_input("Num people", min_value=1, value=2)
        price = st.number_input("Price per person", min_value=0.0, value=100.0)
        dest = st.selectbox("Destination (for map)", options=sorted(df['destination'].unique()))
    if st.button("Add booking"):
        new = {
            "booking_id": f"TMP{np.random.randint(10000,99999)}",
            "booking_date": pd.to_datetime(bdate),
            "customer_name": name or "Manual",
            "email": "",
            "phone": "",
            "tour_package": tour,
            "destination": dest,
            "num_people": nump,
            "price_per_person": price,
            "total_price": nump * price,
            "status": "booked",
            "pickup_lat": np.nan,
            "pickup_lon": np.nan,
            "notes": "Added via dashboard"
        }
        df_f = pd.concat([df_f, pd.DataFrame([new])], ignore_index=True)
        st.success("Booking added (session only). Refresh to reload original data.")

st.markdown("---")
st.caption("Built for Baboon Budget Safaris — contact to customize (sales / marketing filters, deeper funnels, Stripe / M-Pesa integration).")
