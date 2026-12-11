import pandas as pd
import numpy as np
from sqlalchemy import create_engine, URL
from getpass import getpass
from pathlib import Path

print("=" * 60)
print("ENTERPRISE SALES - EXPLORATORY DATA ANALYSIS")
print("=" * 60)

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
    df = pd.read_sql(
        "SELECT * FROM global_superstore_cleaned",
        engine
    )

    print("\n1. DATASET SHAPE")
    print("Total Records:", df.shape[0])
    print("Total Columns:", df.shape[1])

    print("\n2. DATASET INFORMATION")
    df.info()

    print("\n3. MISSING VALUES")
    missing = pd.DataFrame({
        "Missing_Count": df.isnull().sum(),
        "Missing_Percentage": (
            df.isnull().mean() * 100
        ).round(2)
    })
    print(missing)

    print("\n4. DUPLICATE ANALYSIS")
    print("Duplicate Rows:", df.duplicated().sum())
    print("Duplicate Row IDs:", df["row_id"].duplicated().sum())

    print("\n5. DESCRIPTIVE STATISTICS")
    stats = df[
        ["sales", "profit", "quantity",
         "discount", "shipping_cost", "shipping_days"]
    ].describe().round(2)

    print(stats)

    print("\n6. UNIQUE VALUES")
    print("Customers:", df["customer_id"].nunique())
    print("Orders:", df["order_id"].nunique())
    print("Product IDs:", df["product_id"].nunique())
    print("Countries:", df["country"].nunique())
    print("Regions:", df["region"].nunique())
    print("Categories:", df["category"].nunique())

    print("\n7. BUSINESS KPIs")

    revenue = df["sales"].sum()
    profit = df["profit"].sum()
    orders = df["order_id"].nunique()

    margin = profit / revenue * 100 if revenue else np.nan
    aov = revenue / orders if orders else np.nan

    print("Total Revenue:", round(revenue, 2))
    print("Total Profit:", round(profit, 2))
    print("Profit Margin:", round(margin, 2), "%")
    print("Average Order Value:", round(aov, 2))
    print("Total Quantity:", df["quantity"].sum())

    print("\n8. SQL AND PYTHON KPI VALIDATION")

    sql_kpi = pd.read_sql(
        "SELECT * FROM vw_business_kpi",
        engine
    ).iloc[0]

    print("Revenue Match:", np.isclose(
        revenue, float(sql_kpi["total_revenue"]),
        rtol=0, atol=0.01
    ))

    print("Profit Match:", np.isclose(
        profit, float(sql_kpi["total_profit"]),
        rtol=0, atol=0.01
    ))

    print("Orders Match:", orders == sql_kpi["total_orders"])

    output = Path(__file__).parent / "EDA_Reports"
    output.mkdir(exist_ok=True)

    missing.to_csv(output / "missing_values.csv")
    stats.to_csv(output / "descriptive_statistics.csv")

    print("\nReports Saved Successfully")
    print("EDA COMPLETED SUCCESSFULLY")

finally:
    engine.dispose()