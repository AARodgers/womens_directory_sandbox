# For now you have manually download the db in the admin panel under loctions and save it locally
# to do: write a script to get it from digital ocean

# Upload csv and convert it to a pandas DataFrame for further processing
import pandas as pd
import os

def csv_to_dataframe(file_path):
    return pd.read_csv(file_path)

# Function to keep certain columns for further processing if needed
def keep_columns(df, columns_to_keep):
    columns_to_keep = ["column1", "column2", "column3"]
    return df[columns_to_keep]
# Replace with actual column names
df = df[columns_to_keep]
print(df.head())

# Function to add a column to the right of a specific column
def add_column_after(df, column_to_insert_after, new_column_name, new_column_values):
    col_index = df.columns.get_loc(column_to_insert_after) + 1
    df.insert(col_index, new_column_name, new_column_values)
    return df

# Run one function in the file from terminal if file name is my_script.py
# python3 -c "import my_script; my_script.first_function()"


# This tells Python what to actually execute when you run the file directly
if __name__ == "__main__":
  df = csv_to_dataframe("path/to/your/csv/file.csv")
  print(df.head())
  print(df.info())
  print(df.describe())
  print(df.columns)
