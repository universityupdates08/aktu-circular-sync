import os
import re
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

AKTU_URL = "https://erp.aktu.ac.in/Webpages/Public/Circular/frmCircularForWebsite.aspx"
TARGET_API = "https://universityupdates.pythonanywhere.com/api/aktu-circulars/ingest"
SYNC_TOKEN = os.environ.get("CIRCULAR_SYNC_TOKEN", "")

def clean(t):
    return re.sub(r"\s+", " ", (t or "")).strip()

resp = requests.get(AKTU_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
resp.raise_for_status()
soup = BeautifulSoup(resp.text, "html.parser")

items = []
for row in soup.select("table tr"):
    cells = [clean(td.get_text(" ", strip=True)) for td in row.find_all(["td", "th"])]
    link = row.find("a", href=True)
    if len(cells) < 2 or not link:
        continue
    if "vibhag" in " ".join(cells).lower():
        continue
    dept = cells[2] if len(cells) >= 4 and cells[2] else "General"
    title = cells[3] if len(cells) >= 4 and cells[3] else clean(link.get_text(" ", strip=True))
    url = urljoin(AKTU_URL, link["href"].strip())
    if title:
        items.append({"department": dept, "title": title, "original_url": url})

r = requests.post(
    TARGET_API,
    json={"items": items},
    headers={"X-Sync-Token": SYNC_TOKEN},
    timeout=30,
)
print(r.status_code, r.text)
