You can name your DataFrame anything you want (`df`, `locations_df`, `womensdirectory_df`, etc.), and your columns can have whatever names you already use—you just pass those names into `url_col` and `zip_col`.

---

### 1. What Your DataFrame Needs to Look Like

At minimum, the function expects:

* **A URL column** with full web addresses starting with `http://` or `https://` (if yours are missing `https://`, clean them first).
* **A ZIP column** containing the expected ZIP code (5-digit like `80202` or ZIP+4 like `80202-1234` works).
* **Unique row indices** (strongly recommended when using `output_csv` so resume/skip checks don't get confused).

Example of a valid DataFrame (using `locations_df` as the variable name):

| index | name | address | website | zip_code | phone |
| --- | --- | --- | --- | --- | --- |
| 0 | Harbor Women's Clinic | 120 Main St, Denver, CO | [https://harborclinic.org](https://harborclinic.org) | 80202 | 303-555-0101 |
| 1 | Summit Health Collective | 45 Oak Ave, Boulder, CO | [https://summithealth.example](https://www.google.com/search?q=https%3A%2F%2Fsummithealth.example) | 80302-1100 | 303-555-0199 |
| 2 | Valley Care Center | 9 Pine Rd, Golden, CO | [http://valleycare.org](http://valleycare.org) | 80401 | 303-555-0144 |

---

### 2. How to Call It in Your Code

Assume your `verify_homepage_zips` function is saved in a file called `zip_checker.py` (or pasted directly above your call in the same script/notebook).

```python
import pandas as pd
from zip_checker import verify_homepage_zips

# 1. Load your data (name doesn't matter; make sure the index is unique)
locations_df = pd.read_csv("womensdirectory_locations.csv").reset_index(drop=True)

# 2. Run ONE slice (rows 0 through 99) and save to CSV
batch_0 = verify_homepage_zips(
    locations_df,
    slice(0, 100),
    url_col="website",          # matches your DataFrame's URL column name
    zip_col="zip_code",         # matches your DataFrame's ZIP column name
    output_csv="results/zip_checks.csv",
)

# 3. Run ALL rows in chunks of 500 (safe to stop and resume)
checkpoint_path = "results/zip_checks.csv"
for start in range(0, len(locations_df), 500):
    batch = verify_homepage_zips(
        locations_df,
        slice(start, start + 500),
        url_col="website",
        zip_col="zip_code",
        concurrency=100,
        timeout_seconds=10.0,
        output_csv=checkpoint_path,
        skip_already_checked=True,
    )
    print(f"Batch {start}:{start + len(batch)} processed")

```

---

### 3. What You Get Back

* **In Python (returned by each call):** A copy of that slice with two extra columns: `zip_check_status` (e.g., `MATCH`, `MISS_OR_MISMATCH`, `HTTP_404`, `ERR_TimeoutError`, `INVALID_URL`) and `found_zips` (a Python `list` of 5-digit strings).
* **On disk (`output_csv`):** All completed batches appended together, plus a `source_index` column recording which row of `locations_df` each result came from, with `found_zips` stored as a JSON string like `["80202", "80203"]`.

---

### 4. Quick Pre-Flight Checks (Saves Debugging)

* **Missing `https://`?** Fix it before calling: `locations_df["website"] = locations_df["website"].fillna("").str.strip()` and prepend `https://` where needed.
* **Already have a `source_index` column?** Rename or drop it first so `to_write.insert(0, "source_index", ...)` doesn't collide.
* **Running in Jupyter/Colab?** `asyncio.run()` inside `verify_homepage_zips` can conflict with the notebook's event loop—running from a `.py` script avoids that cleanly.
