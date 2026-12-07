import os
import csv
import glob
from sqlalchemy import create_engine, MetaData, Table, Column, String, Integer, Float, inspect, VARCHAR
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import sessionmaker

# ------------- CONFIG ------------- #
DB_USER = "ruisi"
DB_PASS = "qwe123698754!"
DB_HOST = "localhost"
DB_NAME = "dr1_cpy_test"

CSV_FOLDER = "../../../bulk_export_sample"  # folder with your .csv files
# ---------------------------------- #

def guess_type(value):
    """
    A simple type-guessing helper.
    Tries to see if value is integer, float, or else string.
    """
    if value == "":
        # treat empty as string or NULL
        return LONGTEXT
    # Try integer
    try:
        int(value)
        return Integer
    except ValueError:
        pass

    # Try float
    try:
        float(value)
        return Float
    except ValueError:
        pass

    # Fallback string
    return LONGTEXT

def create_table_from_csv(engine, table_name, csv_path):
    """
    Create a table (if not exists) based on the header columns in CSV.
    Dynamically guesses column types from the first data row.
    """
    meta = MetaData()
    meta.reflect(bind=engine)  # reflect existing tables

    if table_name in meta.tables:
        print(f"Table '{table_name}' already exists. Skipping creation.")
        return meta.tables[table_name]

    # Read the CSV header and first data row to guess types
    with open(csv_path, "r", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        first_data = next(reader, None)  # We'll guess types from the first row

    if not header:
        raise ValueError(f"CSV file {csv_path} is empty or missing header.")
    if not first_data:
        # We'll create columns as string if no data row
        print(f"No data rows found in {csv_path}. Creating columns as string.")
        columns = [Column(col, String(255)) for col in header]
    else:
        # guess type from the first row
        columns = []
        for col_name, val in zip(header, first_data):
            col_type = guess_type(val)
            # set a default length for string columns
            if col_type == String:
                columns.append(Column(col_name, String(255)))
            else:
                columns.append(Column(col_name, col_type))

    table = Table(table_name, meta, Column("id_auto", Integer, primary_key=True, autoincrement=True),
                  *columns)

    table.create(checkfirst=True,bind=engine)  # Actually create the table in DB
    return table

def import_csv_to_table(engine, table, csv_path):
    """
    Insert CSV rows into the given SQLAlchemy table object.
    """
    connection = engine.connect()
    with open(csv_path, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        print(f"No data to insert from {csv_path}")
        return

    # Insert rows
    connection.execute(table.insert(), rows)
    connection.close()
    print(f"Inserted {len(rows)} rows into '{table.name}' from {csv_path}")

def main():
    # Create engine for MySQL
    engine_url = f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}/{DB_NAME}?charset=utf8mb4"
    engine = create_engine(engine_url, echo=False)

    # For each CSV in the folder
    csv_files = glob.glob(os.path.join(CSV_FOLDER, "*.csv"))
    if not csv_files:
        print(f"No CSV files found in {CSV_FOLDER}.")
        return

    for csv_file in csv_files:
        # Use filename (without .csv) as table name
        filename = os.path.splitext(os.path.basename(csv_file))[0]
        table_name = filename.lower()  # e.g., "customers.csv" -> "customers"

        print(f"\n--- Processing {csv_file} as table '{table_name}' ---")

        # 1) Create table if needed
        table = create_table_from_csv(engine, table_name, csv_file)

        # 2) Insert data
        import_csv_to_table(engine, table, csv_file)

if __name__ == "__main__":
    main()