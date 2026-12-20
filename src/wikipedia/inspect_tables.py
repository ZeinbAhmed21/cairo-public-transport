
from .settings import get_path
from io import StringIO

from bs4 import BeautifulSoup
import pandas as pd


RAW_FILE = get_path("raw_html")

soup = BeautifulSoup(RAW_FILE.read_bytes(), "html.parser")

tables = soup.select("table.wikitable")

print("=" * 60)
print("WIKIPEDIA TABLE DISCOVERY")
print("=" * 60)

print(f"Total tables found: {len(tables)}")

for index, table in enumerate(tables, start=1):

    heading = table.find_previous(["h2", "h3", "h4"])

    section = heading.get_text(" ", strip=True) if heading else "Unknown"

    print("\n" + "=" * 60)
    print(f"Table Number: {index}")
    print(f"Section: {section}")

    try:
        df = pd.read_html(StringIO(str(table)))[0]

        print(f"Rows: {df.shape[0]}")
        print(f"Columns: {df.shape[1]}")
        print(f"Column Names: {df.columns.tolist()}")

        spanning_rows = sum(
            str(cell["rowspan"]).isdigit() and int(cell["rowspan"]) > 1
            for cell in table.select("[rowspan]")
        )
        print(f"Merged rows: {spanning_rows}")
        spanning_columns = sum(
            str(cell["colspan"]).isdigit() and int(cell["colspan"]) > 1
            for cell in table.select("[colspan]")
        )
        print(f"Merged columns: {spanning_columns}")

        print("\nFirst 3 rows:")
        print(df.head(3).to_string(index=False))

    except Exception as error:
        print(f"Parsing error: {error}")
