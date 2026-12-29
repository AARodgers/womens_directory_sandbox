

# Libraries for running async tasks, finding patterns, file paths, fast web requests, tables, and HTML parsing
import asyncio
import json
import os
import re
from pathlib import Path
import aiohttp
import pandas as pd
from selectolax.lexbor import LexborHTMLParser

# Rule that spots 5-digit ZIP codes (and ignores any -1234 add-on)
ZIP_RE = re.compile(r"\b(\d{5})(?:-\d{4})?\b")


# Checks one website's homepage and looks for the expected ZIP code
async def _check_homepage_zip(
    session: aiohttp.ClientSession,
    url: str | None,
    expected_zip: str | None,
) -> tuple[str, list[str]]:
    # Skip empty or non-web links right away
    if not url or not str(url).startswith(("http://", "https://")):
        return "INVALID_URL", []

    # Pull just the first 5 digits from the ZIP code in your DataFrame
    expected_5 = ZIP_RE.search(str(expected_zip or ""))
    expected_code = expected_5.group(1) if expected_5 else ""

    # Download the homepage and catch errors like 404s or timeouts
    try:
        async with session.get(str(url), allow_redirects=True) as resp:
            if resp.status >= 400:
                return f"HTTP_{resp.status}", []
            html = await resp.text(errors="ignore")
    except Exception as exc:
        return f"ERR_{type(exc).__name__}", []

    # Remove hidden code/styles so random numbers inside scripts don't fool us
    tree = LexborHTMLParser(html)
    for node in tree.css("script, style, noscript"):
        node.decompose()

    # Read the visible text and collect every unique 5-digit number
    text = tree.body.text(separator=" ") if tree.body else html
    found = sorted(set(ZIP_RE.findall(text)))

    # Decide whether the expected ZIP showed up on the homepage
    if not expected_code:
        status = "NO_EXPECTED_ZIP"
    elif expected_code in found:
        status = "MATCH"
    else:
        status = "MISS_OR_MISMATCH"

    return status, found


# Runs _check_homepage_zip on many rows at the same time using a concurrency limit
async def _verify_slice_async(
    df_slice: pd.DataFrame,
    url_col: str,
    zip_col: str,
    concurrency: int,
    timeout_seconds: float,
) -> list[tuple[str, list[str]]]:
    # Set connection pool limits, DNS caching, timeouts, and a polite browser-like header
    connector = aiohttp.TCPConnector(limit=concurrency, ttl_dns_cache=300)
    timeout = aiohttp.ClientTimeout(total=timeout_seconds, connect=min(5.0, timeout_seconds))
    headers = {"User-Agent": "Mozilla/5.0 (compatible; DirectoryVerifier/1.0)"}

    # Open one shared client session and use a semaphore to cap active requests
    async with aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
        headers=headers,
    ) as session:
        sem = asyncio.Semaphore(concurrency)

        async def bound(url, zip_val):
            async with sem:
                return await _check_homepage_zip(session, url, zip_val)

        # Schedule every row in the slice and wait for all checks to finish
        tasks = [
            bound(row[url_col], row[zip_col])
            for _, row in df_slice.iterrows()
        ]
        return await asyncio.gather(*tasks)


# Safely appends a batch DataFrame to CSV, writing headers only once and flushing to disk
def _append_batch_csv(batch_df: pd.DataFrame, output_csv: str | Path, index_col: str = "source_index") -> None:
    out_path = Path(output_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Serialize list values as JSON strings so CSV round-trips cleanly without losing brackets/quotes
    to_write = batch_df.copy()
    to_write.insert(0, index_col, to_write.index)
    to_write["found_zips"] = to_write["found_zips"].apply(json.dumps)

    file_exists = out_path.exists() and out_path.stat().st_size > 0
    mode = "a" if file_exists else "w"
    header = not file_exists

    # Write to a temp file? No—for append, open explicitly, write, flush, and fsync for crash safety
    with open(out_path, mode, newline="", encoding="utf-8") as fh:
        to_write.to_csv(fh, header=header, index=False)
        fh.flush()
        os.fsync(fh.fileno())


# Main function: slices your DataFrame, runs the async checks, optionally appends to CSV, and returns rows
def verify_homepage_zips(
    df: pd.DataFrame,
    row_slice: slice = slice(None),
    *,
    url_col: str = "url",
    zip_col: str = "zip",
    concurrency: int = 100,
    timeout_seconds: float = 10.0,
    output_csv: str | Path | None = None,
    skip_already_checked: bool = True,
) -> pd.DataFrame:
    # Copy only the requested slice of rows so we don't mutate the original DataFrame
    df_slice = df.iloc[row_slice].copy()

    # Handle an empty slice cleanly by adding empty result columns
    if df_slice.empty:
        df_slice["zip_check_status"] = pd.Series(dtype="object")
        df_slice["found_zips"] = pd.Series(dtype="object")
        return df_slice

    # Optionally skip rows whose index is already present in output_csv so resumes don't duplicate
    if output_csv and skip_already_checked:
        out_path = Path(output_csv)
        if out_path.exists() and out_path.stat().st_size > 0:
            existing = pd.read_csv(out_path, usecols=["source_index"])
            done_indices = set(existing["source_index"].tolist())
            df_slice = df_slice[~df_slice.index.isin(done_indices)].copy()
            if df_slice.empty:
                return df_slice

    # Start the async event loop and run the homepage checks
    results = asyncio.run(
        _verify_slice_async(
            df_slice=df_slice,
            url_col=url_col,
            zip_col=zip_col,
            concurrency=concurrency,
            timeout_seconds=timeout_seconds,
        )
    )

    # Attach the status and matched ZIP lists back onto the sliced DataFrame
    df_slice["zip_check_status"] = [status for status, _ in results]
    df_slice["found_zips"] = [found for _, found in results]

    # Persist this batch immediately if a CSV path was supplied
    if output_csv is not None:
        _append_batch_csv(df_slice, output_csv)

    return df_slice


########################

# Run using python -m subfolder.main #becasue of relative imports and module resolution in Python, running as a script directly may not correctly resolve imports from the package structure
