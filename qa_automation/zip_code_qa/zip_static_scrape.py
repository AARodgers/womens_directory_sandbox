# # In terminal install third party packages:
# # pip install aiohttp pandas selectolax

# # Libraries for async loops, text/file paths, fast web requests, tables, and HTML parsing
# from __future__ import annotations
# import asyncio
# import json
# import os
# import re
# from pathlib import Path

# import aiohttp
# import pandas as pd
# from selectolax.lexbor import LexborHTMLParser

# # Pattern that finds 5-digit ZIP codes (ignores optional -1234 extensions)
# ZIP_RE = re.compile(r"\b(\d{5})(?:-\d{4})?\b")


# # Visits one homepage and checks if the expected ZIP code appears on it
# async def _check_homepage_zip(
#     session: aiohttp.ClientSession,
#     url: str | None,
#     expected_zip: str | None,
# ) -> tuple[str, list[str]]:
#     # Reject blank or non-http(s) URLs before making a network call
#     if not url or not str(url).startswith(("http://", "https://")):
#         return "INVALID_URL", []

#     # Normalize the expected ZIP to its first 5 digits
#     # expected_5 = ZIP_RE.search(str(expected_zip or ""))
#     # expected_code = expected_5.group(1) if expected_5 else ""

#     # Fetch the page HTML and convert HTTP/network failures into status labels
#     try:
#         async with session.get(str(url), allow_redirects=True) as resp:
#             if resp.status >= 400:
#                 return f"HTTP_{resp.status}", []
#             html = await resp.text(errors="ignore")
#     except Exception as exc:
#         return f"ERR_{type(exc).__name__}", []

#     # Drop scripts, styles, and noscript blocks so code numbers don't look like ZIPs
#     tree = LexborHTMLParser(html)
#     for node in tree.css("script, style, noscript"):
#         node.decompose()

#     # Collect unique 5-digit numbers from visible page text
#     text = tree.body.text(separator=" ") if tree.body else html
#     found = sorted(set(ZIP_RE.findall(text)))

#     # Classify whether the expected ZIP matched what was found
#     if not expected_code:
#         status = "NO_EXPECTED_ZIP"
#     elif expected_code in found:
#         status = "MATCH"
#     else:
#         status = "MISS_OR_MISMATCH"

#     return status, found


# # Runs homepage checks across a slice of rows with a concurrency cap
# async def _verify_slice_async(
#     df_slice: pd.DataFrame,
#     url_col: "Website",
#     zip_col: "Zip",
#     concurrency: int,
#     timeout_seconds: float,
# ) -> list[tuple[str, list[str]]]:
#     # Configure connection pooling, DNS caching, timeouts, and User-Agent
#     connector = aiohttp.TCPConnector(limit=concurrency, ttl_dns_cache=300)
#     timeout = aiohttp.ClientTimeout(total=timeout_seconds, connect=min(5.0, timeout_seconds))
#     headers = {"User-Agent": "Mozilla/5.0 (compatible; DirectoryVerifier/1.0)"}

#     # Share one session and use a semaphore to limit simultaneous requests
#     async with aiohttp.ClientSession(
#         connector=connector,
#         timeout=timeout,
#         headers=headers,
#     ) as session:
#         sem = asyncio.Semaphore(concurrency)

#         async def bound(url, zip_val):
#             async with sem:
#                 return await _check_homepage_zip(session, url, zip_val)

#         # Run all row checks concurrently and wait for completion
#         tasks = [
#             bound(row[url_col], row[zip_col])
#             for _, row in df_slice.iterrows()
#         ]
#         return await asyncio.gather(*tasks)


# # Appends a batch of results to CSV safely (creates header once, flushes & fsyncs)
# def _append_batch_csv(
#     batch_df: pd.DataFrame,
#     output_csv: str | Path,
#     index_col: str = "source_index",
# ) -> None:
#     out_path = Path(output_csv)
#     out_path.parent.mkdir(parents=True, exist_ok=True)

#     # Store original row index and JSON-encode list values for clean CSV reloads
#     to_write = batch_df.copy()
#     to_write.insert(0, index_col, to_write.index)
#     to_write["found_zips"] = to_write["found_zips"].apply(json.dumps)

#     file_exists = out_path.exists() and out_path.stat().st_size > 0
#     mode = "a" if file_exists else "w"
#     header = not file_exists

#     with open(out_path, mode, newline="", encoding="utf-8") as fh:
#         to_write.to_csv(fh, header=header, index=False)
#         fh.flush()
#         os.fsync(fh.fileno())


# # Main entry point: slices the DataFrame, verifies ZIPs, optionally checkpoints, returns slice
# def verify_homepage_zips(
#     df: pd.DataFrame,
#     row_slice: slice = slice(None),
#     *,
#     url_col: str = "url",
#     zip_col: str = "zip",
#     concurrency: int = 100,
#     timeout_seconds: float = 10.0,
#     output_csv: str | Path | None = None,
#     skip_already_checked: bool = True,
# ) -> pd.DataFrame:
#     # Slice rows without modifying the caller's DataFrame
#     df_slice = df.iloc[row_slice].copy()
#     if df_slice.empty:
#         df_slice["zip_check_status"] = pd.Series(dtype="object")
#         df_slice["found_zips"] = pd.Series(dtype="object")
#         return df_slice

#     # Skip rows already recorded in the checkpoint CSV when resuming
#     if output_csv and skip_already_checked:
#         out_path = Path(output_csv)
#         if out_path.exists() and out_path.stat().st_size > 0:
#             existing = pd.read_csv(out_path, usecols=["source_index"])
#             done_indices = set(existing["source_index"].tolist())
#             df_slice = df_slice[~df_slice.index.isin(done_indices)].copy()
#             if df_slice.empty:
#                 return df_slice

#     # Execute async verification for the remaining rows
#     results = asyncio.run(
#         _verify_slice_async(
#             df_slice=df_slice,
#             url_col=url_col,
#             zip_col=zip_col,
#             concurrency=concurrency,
#             timeout_seconds=timeout_seconds,
#         )
#     )

#     # Attach check outcomes to the sliced DataFrame
#     df_slice["zip_check_status"] = [status for status, _ in results]
#     df_slice["found_zips"] = [found for _, found in results]

#     # Save batch progress to disk if requested
#     if output_csv is not None:
#         _append_batch_csv(df_slice, output_csv)

#     return df_slice


# # Load data, run in 500-row batches, and append checkpoints (no __main__ guard needed for direct runs)
# zip_df = pd.read_csv("zip_code_qa.csv")
# checkpoint_path = "/Users/amandarodgers/code/womens_directory_sandbox/qa_automation/zip_code_qaresults/zip_checks.csv"

# for start in range(0, len(zip_df), 500):
#     batch = verify_homepage_zips(
#         zip_df,
#         slice(start, start + 300),
#         url_col="Website",
#         zip_col="Zip",
#         concurrency=50,
#         timeout_seconds=10.0,
#         output_csv=checkpoint_path,
#         skip_already_checked=True,
#     )
#     print(f"Finished rows {start}:{start + 500} ({len(batch)} newly checked)")


###########

from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path
from typing import Optional, Union

import aiohttp
import pandas as pd
from selectolax.lexbor import LexborHTMLParser

# Pattern that finds 5-digit ZIP codes (ignores optional -1234 extensions)
ZIP_RE = re.compile(r"\b(\d{5})(?:-\d{4})?\b")


# Visits one homepage and checks if the expected ZIP code appears on it
async def _check_homepage_zip(
    session: aiohttp.ClientSession,
    url: Optional[str],
    expected_zip: Optional[str],
) -> tuple[str, list[str]]:
    # Reject blank or non-http(s) URLs before making a network call
    if not url or not str(url).startswith(("http://", "https://")):
        return "INVALID_URL", []

    # Always initialize expected_code before parsing so it can never be unbound
    expected_code = ""
    expected_match = ZIP_RE.search(str(expected_zip or ""))
    if expected_match:
        expected_code = expected_match.group(1)

    # Fetch the page HTML and convert HTTP/network failures into status labels
    try:
        async with session.get(str(url), allow_redirects=True) as resp:
            if resp.status >= 400:
                return f"HTTP_{resp.status}", []
            html = await resp.text(errors="ignore")
    except Exception as exc:
        return f"ERR_{type(exc).__name__}", []

    # Drop scripts, styles, and noscript blocks so code numbers don't look like ZIPs
    tree = LexborHTMLParser(html)
    for node in tree.css("script, style, noscript"):
        node.decompose()

    # Collect unique 5-digit numbers from visible page text
    text = tree.body.text(separator=" ") if tree.body else html
    found = sorted(set(ZIP_RE.findall(text)))

    # Classify whether the expected ZIP matched what was found
    if not expected_code:
        status = "NO_EXPECTED_ZIP"
    elif expected_code in found:
        status = "MATCH"
    else:
        status = "MISS_OR_MISMATCH"

    return status, found


# Runs homepage checks across a slice of rows with a concurrency cap
async def _verify_slice_async(
    df_slice: pd.DataFrame,
    url_col: "Website",
    zip_col: "Zip",
    concurrency: int,
    timeout_seconds: float,
) -> list[tuple[str, list[str]]]:
    # Configure connection pooling, DNS caching, timeouts, and User-Agent
    connector = aiohttp.TCPConnector(limit=concurrency, ttl_dns_cache=300)
    timeout = aiohttp.ClientTimeout(total=timeout_seconds, connect=min(5.0, timeout_seconds))
    headers = {"User-Agent": "Mozilla/5.0 (compatible; DirectoryVerifier/1.0)"}

    # Share one session and use a semaphore to limit simultaneous requests
    async with aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
        headers=headers,
    ) as session:
        sem = asyncio.Semaphore(concurrency)

        async def bound(url: Optional[str], zip_val: Optional[str]) -> tuple[str, list[str]]:
            async with sem:
                return await _check_homepage_zip(session, url, zip_val)

        # Run all row checks concurrently and wait for completion
        tasks = [
            bound(row[url_col], row[zip_col])
            for _, row in df_slice.iterrows()
        ]
        return await asyncio.gather(*tasks)


# Appends a batch of results to CSV safely (creates header once, flushes & fsyncs)
def _append_batch_csv(
    batch_df: pd.DataFrame,
    output_csv: Union[str, Path],
    index_col: str = "source_index",
) -> None:
    out_path = Path(output_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Store original row index and JSON-encode list values for clean CSV reloads
    to_write = batch_df.copy()
    to_write.insert(0, index_col, to_write.index)
    to_write["found_zips"] = to_write["found_zips"].apply(json.dumps)

    file_exists = out_path.exists() and out_path.stat().st_size > 0
    mode = "a" if file_exists else "w"
    header = not file_exists

    with open(out_path, mode, newline="", encoding="utf-8") as fh:
        to_write.to_csv(fh, header=header, index=False)
        fh.flush()
        os.fsync(fh.fileno())


# Main entry point: slices the DataFrame, verifies ZIPs, optionally checkpoints, returns slice
def verify_homepage_zips(
    df: pd.DataFrame,
    row_slice: slice = slice(None),
    *,
    url_col: str = "url",
    zip_col: str = "zip",
    concurrency: int = 100,
    timeout_seconds: float = 10.0,
    output_csv: Optional[Union[str, Path]] = None,
    skip_already_checked: bool = True,
) -> pd.DataFrame:
    # Slice rows without modifying the caller's DataFrame
    df_slice = df.iloc[row_slice].copy()
    if df_slice.empty:
        df_slice["zip_check_status"] = pd.Series(dtype="object")
        df_slice["found_zips"] = pd.Series(dtype="object")
        return df_slice

    # Skip rows already recorded in the checkpoint CSV when resuming
    if output_csv and skip_already_checked:
        out_path = Path(output_csv)
        if out_path.exists() and out_path.stat().st_size > 0:
            existing = pd.read_csv(out_path, usecols=["source_index"])
            done_indices = set(existing["source_index"].tolist())
            df_slice = df_slice[~df_slice.index.isin(done_indices)].copy()
            if df_slice.empty:
                return df_slice

    # Execute async verification for the remaining rows
    results = asyncio.run(
        _verify_slice_async(
            df_slice=df_slice,
            url_col=url_col,
            zip_col=zip_col,
            concurrency=concurrency,
            timeout_seconds=timeout_seconds,
        )
    )

    # Attach check outcomes to the sliced DataFrame
    df_slice["zip_check_status"] = [status for status, _ in results]
    df_slice["found_zips"] = [found for _, found in results]

    # Save batch progress to disk if requested
    if output_csv is not None:
        _append_batch_csv(df_slice, output_csv)

    return df_slice


# Load data, run in 300-row batches, and append checkpoints (no __main__ guard needed for direct runs)
zip_df = pd.read_csv("zip_code_qa.csv")
checkpoint_path = "/Users/amandarodgers/code/womens_directory_sandbox/qa_automation/zip_code_qaresults/zip_checks.csv"

for start in range(0, len(zip_df), 300):
    batch = verify_homepage_zips(
        zip_df,
        slice(start, start + 300),
        url_col="Website",
        zip_col="Zip",
        concurrency=50,
        timeout_seconds=10.0,
        output_csv=checkpoint_path,
        skip_already_checked=True,
    )
    print(f"Finished rows {start}:{start + 300} ({len(batch)} newly checked)")
