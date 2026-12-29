import pandas as pd
import os

def csv_to_dataframe(file_path):
    df = pd.read_csv(file_path)
    return df

def keep_columns(df, columns):
    return df[columns]



if __name__ == "__main__":
  df = csv_to_dataframe(
      "/Users/amandarodgers/Desktop/WD/QA/df_qa.csv"
  )

  df = keep_columns(df, ["Id", "location_name", "Address1", "Zip", "Website", "url_qa"])
  print(df.head())
