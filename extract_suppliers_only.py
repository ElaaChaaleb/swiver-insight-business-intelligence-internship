import requests
import json
import time

TOKEN = "SW-55JcPQemzUGkuDDfqikL"
HEADERS = {
    "X-AUTH-TOKEN": TOKEN,
    "User-Agent": "PostmanRuntime/7.36.0",
    "Accept": "application/json",
}
BASE_URL = "https://sandbox-server.swiver.io/open_api"

# Webservice 1: get the list of supplier IDs
supplier_ids = []
offset = 0
while True:
    url = f"{BASE_URL}/suppliers/?limit=50&offset={offset}"
    response = requests.get(url, headers=HEADERS, timeout=15)
    if response.status_code != 200:
        print(f"Stopped: status {response.status_code}")
        break
    data = response.json()
    items = data if isinstance(data, list) else data.get("rows", [])
    if not items:
        break
    for item in items:
        supplier_ids.append(item["id"])
    print(f"Page at offset {offset}: got {len(items)} items")
    offset += 50
    time.sleep(1)

print(f"Found {len(supplier_ids)} supplier IDs: {supplier_ids}")

# Webservice 2: get full detail per supplier ID
saved = 0
with open("suppliers.jsonl", "w", encoding="utf-8") as f:
    for sid in supplier_ids:
        url = f"{BASE_URL}/suppliers/{sid}"
        response = requests.get(url, headers=HEADERS, timeout=15)
        if response.status_code == 200:
            f.write(json.dumps(response.json(), ensure_ascii=False) + "\n")
            saved += 1
            print(f"Saved supplier id={sid}")
        else:
            print(f"Skipped supplier id={sid}: status {response.status_code}")
        time.sleep(1)

print(f"\nDONE. Saved {saved} suppliers to suppliers.jsonl")
