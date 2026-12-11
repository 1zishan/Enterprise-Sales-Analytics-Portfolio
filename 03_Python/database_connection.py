import pandas as pd
from sqlalchemy import create_engine, URL
from getpass import getpass

print("ENTERPRISE SALES ANALYTICS")
print("-" * 50)

password = getpass("Enter MySQL Password: ")

url = URL.create(
    drivername="mysql+mysqlconnector",
    username="root",
    password=password,
    host="localhost",
    port=3306,
    database="retail_sales"
)

engine = create_engine(url)

try:
    with engine.connect() as connection:

        print("MySQL Connection Successful")

        query = """
        SELECT *
        FROM global_superstore_cleaned
        """

        df = pd.read_sql(query, connection)

        print("Data Loaded Successfully")
        print("Total Records:", df.shape[0])
        print("Total Columns:", df.shape[1])

        print("\nFirst 5 Records:")
        print(df.head())

except Exception as e:
    print("Error:", e)

finally:
    engine.dispose()