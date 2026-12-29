# Purpose of this script to iterate through all of the websites/urls in the csv to see if they are reachable and return a valid response, ensuring they are correctly formatted and accessible
# Notes on http requests:
# URL request codes are officially called HTTP status codes—three-digit numbers (100–599) a web server sends back to tell your browser or app how a request went. The first digit sets the category, so you can usually tell right away whether things worked, redirected, or broke.

# The 5 main categories

# • 1xx (Informational): Request received; the server is still working on it.
# • 2xx (Success): Everything went through as expected.
# • 3xx (Redirection): The resource lives somewhere else or needs an extra step.
# • 4xx (Client Error): Something looks off with the request (bad URL, missing login, rate limit).
# • 5xx (Server Error): The request looked fine, but the server tripped up while handling it.

# Codes you'll run into most

# • 200 OK: Standard success; the page or data came back.
# • 201 Created: A request (usually in an API) created something new.
# • 204 No Content: Worked, with nothing to send back in the body.
# • 301 Moved Permanently: Sent to a new URL for good; search engines update to the new one.
# • 302 Found / 307 Temporary Redirect: Sent somewhere else for now, keeping the original URL in mind.
# • 304 Not Modified: Your cached copy is still fresh, so no need to re-download.
# • 400 Bad Request: Malformed syntax or invalid parameters.
# • 401 Unauthorized: Missing or invalid authentication credentials.
# • 403 Forbidden: Logged in (or recognized), but not allowed to view it.
# • 404 Not Found: Nothing exists at that URL.
# • 410 Gone: Deliberately and permanently removed (stronger than a 404).
# • 429 Too Many Requests: You hit a rate limit; slow down and retry later.
# • 500 Internal Server Error: Generic crash or unhandled bug on the server.
# • 502 Bad Gateway: A proxy or gateway got a bad response from upstream.
# • 503 Service Unavailable: Overloaded or down for maintenance—usually temporary.
# • 504 Gateway Timeout: Upstream took too long to answer.

# Notes of responses:
# 403, 429, 502, 503, 504, connection error indicate temporary issues that may resolve on retry.
# To Check: 404 is Page Not Found, connection_error and timeout needs looking into

import pandas as pd
import os
import requests
from csv_to_df import csv_to_dataframe, rename_columns, keep_columns, export_to_csv

def check_website_status(df, timeout=10, limit=None):
  df = df.copy()

  # Ensure target columns exist with their QA dtypes across all rows
  if "url_qa" in df.columns:
    df["url_qa"] = df["url_qa"].astype("boolean")
  else:
    df["url_qa"] = pd.Series(pd.NA, index=df.index, dtype="boolean")

  if "url_status_code" in df.columns:
    df["url_status_code"] = df["url_status_code"].astype("Int64")
  else:
    df["url_status_code"] = pd.Series(pd.NA, index=df.index, dtype="Int64")

  if "url_qa_reason" in df.columns:
    df["url_qa_reason"] = df["url_qa_reason"].astype("string")
  else:
    df["url_qa_reason"] = pd.Series(pd.NA, index=df.index, dtype="string")

  if limit is not None:
    if limit < 0:
      raise ValueError("limit must be non-negative or None")
    target_index = df.index[:limit]
  else:
    target_index = df.index

  headers = {"User-Agent": "Mozilla/5.0 (compatible; QA-Checker/1.0)"}

  for idx in target_index:
    url = df.loc[idx, "Website"]

    if pd.isna(url) or not str(url).strip():
      df.loc[idx, "url_qa"] = False
      df.loc[idx, "url_qa_reason"] = "missing_url"
      continue

    url = str(url).strip()
    if not url.startswith(("http://", "https://")):
      url = "https://" + url

    try:
      response = requests.get(
          url, timeout=timeout, headers=headers, allow_redirects=True
      )
      df.loc[idx, "url_status_code"] = response.status_code

      if response.status_code == 200:
        df.loc[idx, "url_qa"] = True
        df.loc[idx, "url_qa_reason"] = ""
      else:
        df.loc[idx, "url_qa"] = False
        df.loc[idx, "url_qa_reason"] = f"http_{response.status_code}"

    except requests.Timeout:
      df.loc[idx, "url_qa"] = False
      df.loc[idx, "url_qa_reason"] = "timeout"
    except requests.ConnectionError:
      df.loc[idx, "url_qa"] = False
      df.loc[idx, "url_qa_reason"] = "connection_error"
    except requests.RequestException as exc:
      df.loc[idx, "url_qa"] = False
      df.loc[idx, "url_qa_reason"] = type(exc).__name__

  return df


if __name__ == "__main__":
  df = csv_to_dataframe(
      "/Users/amandarodgers/Desktop/WD/QA/df_qa.csv"
  )

  df = keep_columns(df, ["Id", "Website", "url_qa"])
  # print(df.head())

  # Smoke test on the first 10 rows
  # df_sample = check_website_status(df, limit=10)

  # Full QA run across all 278 rows
  df_full = check_website_status(df, timeout=10, limit=None)
  print(df_full.head(20))

  export_to_csv(df_full, "/Users/amandarodgers/Desktop/WD/QA/website_status.csv")
