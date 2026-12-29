import pandas as pd
import os

def csv_to_dataframe(file_path):
    df = pd.read_csv(file_path)
    return df

def keep_columns(df, columns):
    return df[columns]

# Function to export df to csv in same directory
def export_to_csv(df, file_name):
    directory = os.path.dirname(file_name)
    if not os.path.exists(directory):
        os.makedirs(directory)
    df.to_csv(file_name, index=False)

# Function to add an index column to the DataFrame
# def add_index_column(df, column_name="Index"):
#     df[column_name] = range(1, len(df) + 1)
#     return df


if __name__ == "__main__":
  df = csv_to_dataframe(
      "/Users/amandarodgers/Desktop/WD/QA/df_qa.csv"
  )
  df = keep_columns(df, ["Id", "location_name", "Address1", "Zip", "Website"])
  print(df.head())

  export_to_csv(df, "/Users/amandarodgers/code/womens_directory_sandbox/qa_automation/zip_code_qa/zip_code_qa.csv")
