import os
import sys
import subprocess

# List of required packages
required_packages = [
    "pandas",
    "numpy",
    "datetime"
]

# Install any that are missing
for package in required_packages:
    try:
        __import__(package)
    except ImportError:
        print(f"Installing missing package: {package}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package]) 
        
        
import pandas as pd
import numpy as np
import datetime as dt

# Set seed for reproducibility
np.random.seed(42)

# --- Define tours and destinations ---
tours = [
    "3 Days Masai Mara Camping Safari",
    "4 Days Masai Mara + Lake Nakuru Safari",
    "5 Days Amboseli + Tsavo West Safari",
    "6 Days Kenya Highlights Safari",
    "2 Days Amboseli National Park Safari",
    "3 Days Diani Beach Getaway",
    "7 Days Kenya Classic Adventure"
]

destinations = [
    "Masai Mara",
    "Lake Nakuru",
    "Amboseli",
    "Tsavo West",
    "Naivasha",
    "Diani Beach",
    "Samburu"
]

statuses = ["booked", "paid", "cancelled"]

# --- Generate random data ---
num_rows = 100
start_date = dt.date(2024, 1, 1)
end_date = dt.date(2025, 10, 10)
date_range = pd.date_range(start_date, end_date).to_pydatetime().tolist()

data = []
for i in range(num_rows):
    booking_id = f"B{1000 + i}"
    booking_date = np.random.choice(date_range)
    tour = np.random.choice(tours)
    destination = np.random.choice(destinations)
    num_people = np.random.randint(1, 6)
    price_per_person = np.random.choice([120, 150, 180, 200, 250, 300, 350])
    total_price = num_people * price_per_person
    status = np.random.choice(statuses, p=[0.5, 0.45, 0.05])
    pickup_lat = -1.3 + np.random.normal(0, 0.4)   # Kenya-ish
    pickup_lon = 36.8 + np.random.normal(0, 0.4)
    customer_name = f"Customer_{i+1}"
    email = f"customer{i+1}@example.com"
    phone = f"+2547{np.random.randint(10000000, 99999999)}"
    notes = np.random.choice([
        "Returning client",
        "New lead from WhatsApp",
        "Referred by partner",
        "Online booking",
        "Requested custom package",
        ""
    ])
    
    data.append([
        booking_id,
        booking_date.strftime("%Y-%m-%d"),
        customer_name,
        email,
        phone,
        tour,
        destination,
        num_people,
        price_per_person,
        total_price,
        status,
        round(pickup_lat, 4),
        round(pickup_lon, 4),
        notes
    ])

# --- Create DataFrame ---
columns = [
    "booking_id",
    "booking_date",
    "customer_name",
    "email",
    "phone",
    "tour_package",
    "destination",
    "num_people",
    "price_per_person",
    "total_price",
    "status",
    "pickup_lat",
    "pickup_lon",
    "notes"
]

df = pd.DataFrame(data, columns=columns)

# --- Save to CSV ---
df.to_csv("bookings_sample.csv", index=False)

print("✅ bookings_sample.csv created successfully with 100 rows!")
