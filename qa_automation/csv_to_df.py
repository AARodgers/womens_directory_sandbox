# For now you have manually download the db in the admin panel under loctions and save it locally
# to do: write a script to get it from digital ocean

# Upload csv and convert it to a pandas DataFrame for further processing
import pandas as pd

def csv_to_dataframe(file_path):
    return pd.read_csv(file_path)

df = csv_to_dataframe("path/to/your/csv/file.csv")
print(df.head())
print(df.info())
print(df.describe())
print(df.columns)

# Keep certain columns for further processing if needed
columns_to_keep = ["column1", "column2", "column3"]  # Replace with actual column names
df = df[columns_to_keep]
print(df.head())


