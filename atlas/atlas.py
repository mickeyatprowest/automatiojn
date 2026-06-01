import requests
import pandas as pd
import os

BASE_URL = "https://admin.permaconn.com"

USERNAME = os.getenv('USERNAME')
PASSWORD = os.getenv('PASSWORD')

# Login
login = requests.post(
    f"{BASE_URL}/v2/login",
    json={
        "username": USERNAME,
        "password": PASSWORD
    }
)

login.raise_for_status()

token = login.json()["token"]

# Get fleet
fleet = requests.get(
    f"{BASE_URL}/v2/fleet-new",
    headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/json"
    },
    params={
        "page[limit]": 60000
    }
)

fleet.raise_for_status()

data = fleet.json()["data"]

df = pd.json_normalize(data)

df.to_csv("permaconn_fleet.csv", index=False)

print(f"Exported {len(df)} devices")
