import os
import re
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

AKTU_URL = "https://erp.aktu.ac.in/Webpages/Public/Circular/frmCircularForWebsite.aspx"
TARGET_API = "https://universityupdates.pythonanywhere.com/api/aktu-circulars/ingest"
SYNC_TOKEN = os.environ.get("CIRCULAR_SYNC_TOKEN", "").strip()


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def fetch_circulars() -> list[dict]:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    resp = requests.get(AKTU_URL, headers=headers, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    items = []
    seen = set()

    for row in soup.select("table tr"):
        cells = [clean(td.get_text(" ", strip=True)) for td in row.find_all("td")]
        if len(cells) < 2:
            continue

        link = row.find("a", href=True)
        if not link:
            continue

        href = link["href"].strip()
        if not href or href.lower().startswith("javascript:"):
            continue

        joined_lower = " ".join(cells).lower()
        if "vibhag" in joined_lower and ("sheershak" in joined_lower or "title" in joined_lower):
            continue

        dept = cells[2] if len(cells) >= 4 and cells[2] else "General"
        title = cells[3] if len(cells) >= 4 and cells[3] else clean(link.get_text(" ", strip=True))
        full_url = urljoin(AKTU_URL, href)

        if not title:
            continue

        key = (dept.lower(), title.lower(), full_url.lower())
        if key in seen:
            continue
        seen.add(key)

        items.append({
            "department": dept,
            "title": title,
            "original_url": full_url,
        })

    return items


def main() -> None:
    items = fetch_circulars()
    print(f"Parsed items: {len(items)}")
    if items:
        print("Sample:", items[0])

    if not items:
        print("No circulars parsed; skipping POST to avoid false sync.")
        return

    headers = {"Content-Type": "application/json"}
    if SYNC_TOKEN:
        headers["X-Sync-Token"] = SYNC_TOKEN

    resp = requests.post(
        TARGET_API,
        json={"items": items},
        headers=headers,
        timeout=30,
    )
    print("Ingest response:", resp.status_code, resp.text)
    resp.raise_for_status()


if __name__ == "__main__":
    main()
