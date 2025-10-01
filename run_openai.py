from playwright.sync_api import sync_playwright
import openai, json, re, csv
from openai import OpenAI
import os

endpoint = os.getenv("endpoint")
api_key = os.getenv("api_key")
deployment_name = os.getenv("deployment_name")
client = OpenAI(
    base_url=endpoint,
    api_key=api_key
)

system_prompt = """
You are a senior data scientist that will be given messy scraped data from BeautifulSoup.
Your job is to clean that data and turn it into a JSON array that can later be turned into a CSV.
Rules:
1. Only include these fields: rank, mark (formatted as HH:MM:SS), competitor, country, date.
2. Always output valid JSON, no extra text.
"""

all_rows = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    for page_num in range(1, 11):
        url = f"https://worldathletics.org/records/all-time-toplists/road-running/marathon/all/men/senior?regionType=world&page={page_num}&bestResultsOnly=true&firstDay=1899-12-31&lastDay=2025-09-22&maxResultsByCountry=all&eventId=10229634&ageCategory=senior"
        page.goto(url, timeout=60000)
        
        # Wait for table rows to load
        page.wait_for_selector("table.records-table tbody tr", timeout=60000)
        rows = page.query_selector_all("table.records-table tbody tr")
        
        if not rows:
            print(f"No rows found on page {page_num}, stopping early.")
            break  # no more rows, exit loop
        
        for row in rows:
            cells = row.query_selector_all("td")
            row_text = [cell.inner_text().strip() for cell in cells]
            all_rows.append(row_text)

    browser.close()

def chunk_list(lst, chunk_size):
    for i in range(0, len(lst), chunk_size):
        yield lst[i:i+chunk_size]

all_data = []

for chunk in chunk_list(all_rows, 10):
    table_text = "\n".join(["\t".join(row) for row in chunk])
    prompt = f"""
Turn the following scraped text into structured JSON with fields:
rank, mark, competitor, country, date.

Scraped data:
{table_text}
"""
    response = client.chat.completions.create(
        model=deployment_name,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )

    raw_json = response.choices[0].message.content.strip()

    try:
        data_chunk = json.loads(raw_json)
    except json.JSONDecodeError:
        match = re.search(r"\[.*\]", raw_json, re.DOTALL)
        if match:
            data_chunk = json.loads(match.group(0))
        else:
            raise ValueError(f"No valid JSON found in response:\n{raw_json}")

    all_data.extend(data_chunk)

with open("marathon_data.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=all_data[0].keys())
    writer.writeheader()
    writer.writerows(all_data)