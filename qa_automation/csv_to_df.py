# For now you have manually download the db in the admin panel under loctions and save it locally
# Note: For date, use this format: YYYY-MM-DD, e.g., 2026-12-28
# to do: write a script to get it from digital ocean

# Upload csv and convert it to a pandas DataFrame for further processing
import pandas as pd
import os

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 0)  # Uses the terminal width (or set e.g. 1000)

# Check if file exist and where it is
# file_path = "/Users/amandarodgers/Desktop/WD/QA/Newest_QA_2026-12-19.csv"
# print("Exists?:", os.path.exists(file_path))
# print("Current folder:", os.getcwd())

def csv_to_dataframe(file_path):
    df = pd.read_csv(file_path)
    return df

# Function to remove rows where a specific column has a certain value
def remove_rows_by_value(df, column_name, value_to_remove):
    return df[df[column_name] != value_to_remove]

# Function that specifically renames columns by providing old and new column names
def rename_columns(df, columns_mapping):
    df = df.rename(columns=columns_mapping)
    return df

# Function to hard code change columns to string datatype
def change_columns_to_string(df):
    string_cols = [
      "location_name",
      "Address1",
      "Address2",
      "City",
      "State",
      "Zip",
      "Website",
      "url_qa",
      "changes_qa",
      "phone_number_name",
      "phone_number",
      "email_address",
      "email_name",
    ]
    df[string_cols] = df[string_cols].astype("string")

    for col in ["call_text_boolean", "sms_boolean"]:
      df[col] = (
          df[col]
          .astype("string")
          .str.strip()
          .str.lower()
          .map({"true": True, "false": False})
          .astype("boolean")
      )

    df["date_qa"] = pd.to_datetime(df["date_qa"], errors="coerce")
    return df

# Function to keep only certain columns for further processing
def keep_columns(df, columns_to_keep):
    return df[columns_to_keep]

# Function to export dataframe to CSV
def export_to_csv(df, file_path):
    df.to_csv(file_path, index=False)
    print(f"Dataframe exported to {file_path}")

# Function to name columns and change their data types simultaneously
# def rename_and_change_dtype(df, columns_mapping, columns_dtypes):
#     df = df.rename(columns=columns_mapping)
#     for column_name, new_dtype in columns_dtypes.items():
#         df[column_name] = df[column_name].astype(new_dtype)
#     return df

# Function tochange the datatype of multiple columns at once
# def change_multiple_columns_dtype(df, columns_dtypes):
#     for column_name, new_dtype in columns_dtypes.items():
#         df[column_name] = df[column_name].astype(new_dtype)
#     return df

# Function to change the name of a certain column
# def rename_column(df, old_column_name, new_column_name):
#     df = df.rename(columns={old_column_name: new_column_name})
#     return df

# Function to change the data type of a certain column
# def change_column_dtype(df, column_name, new_dtype):
#     df[column_name] = df[column_name].astype(new_dtype)
#     return df

# # Function to keep certain columns for further processing if needed
# def keep_columns(df, columns_to_keep):
#     columns_to_keep = ["column1", "column2", "column3"]
#     return df[columns_to_keep]
# # Replace with actual column names
# df = df[columns_to_keep]
# print(df.head())

# # Function to add a column to the right of a specific column
# def add_column_after(df, column_to_insert_after, new_column_name, new_column_values):
#     col_index = df.columns.get_loc(column_to_insert_after) + 1
#     df.insert(col_index, new_column_name, new_column_values)
#     return df

# # Run one function in the file from terminal if file name is my_script.py
# # python3 -c "import my_script; my_script.first_function()"

# Print one row vertically
# print(df.iloc[0].to_string())

# Print a slice of columns. Ex columns 5-12
# print(df.iloc[:5, 5:12])

# To print columns in terminal:
#python3 -c 'import pandas as pd; df = pd.read_csv("/Users/amandarodgers/Desktop/WD/QA/Newest_QA_2026-12-19.csv"); print(list(df.columns))'


# This tells Python what to actually execute when you run the file directly
if __name__ == "__main__":
  df = csv_to_dataframe("/Users/amandarodgers/Desktop/WD/QA/Newest_QA_2026-12-19.csv")
  # print(df.head())
  # print(df.info())
  # print(df.describe())
  # print(df.columns)

  df = remove_rows_by_value(df, "Visible", False)
  # print(df.info())

  columns_mapping = {
      "Date QA was Completed (Example: 2026_12_12 )": "date_qa",
      "Changes Needed to be made on Location in Database": "changes_qa",
      "Name": "location_name",
      "Name [Phone numbers]": "phone_number_name",
      "Number [Phone numbers]": "phone_number",
      "Call [Phone numbers]": "call_text_boolean",
      "Sms [Phone numbers]": "sms_boolean",
      "Address [Emails]": "email_address",
      "Name [Emails]": "email_name",
  }

  df = rename_columns(df, columns_mapping)
  # print(df.head())
  # print(df.info())
  print(list(df.columns))

  df = change_columns_to_string(df)
  # print(df.info())

  df_qa = keep_columns(df, ["Id", "date_qa", "changes_qa", "location_name","Address1", "Address2", "Zip", "phone_number", "email_address", "Website", "url_qa"])
  print(df_qa.head())
  print(df_qa.info())

  export_to_csv(df_qa, "/Users/amandarodgers/Desktop/WD/QA/df_qa.csv")
