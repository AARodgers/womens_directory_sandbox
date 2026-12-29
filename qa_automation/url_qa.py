# Purpose of this script to iterate through all of the websites/urls in the csv to see if they are reachable and return a valid response, ensuring they are correctly formatted and accessible

import pandas as pd
import os
import requests
from csv_to_df import csv_to_dataframe, rename_columns, keep_columns, export_to_csv

import pandas as pd
import requests

import pandas as pd
import requests


import pandas as pd
import requests

import pandas as pd
import requests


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

  export_to_csv(df_full, "/Users/amandarodgers/Desktop/WD/QA/df_qa_full.csv")
