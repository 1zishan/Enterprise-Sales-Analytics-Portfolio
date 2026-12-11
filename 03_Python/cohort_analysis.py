import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from sqlalchemy import create_engine, URL
from getpass import getpass
from pathlib import Path

print("=" * 60)
print("ENTERPRISE SALES - COHORT ANALYSIS")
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
finally:
    engine.dispose()

df["order_date"] = pd.to_datetime(df["order_date"])

output = Path(__file__).parent / "Cohort_Reports"
output.mkdir(exist_ok=True)

# 1. ORDER MONTH AND COHORT MONTH

df["order_month"] = df["order_date"].dt.to_period("M")

df["cohort_month"] = df.groupby(
    "customer_id"
)["order_month"].transform("min")

# 2. COHORT INDEX

df["cohort_index"] = (
    (df["order_month"].dt.year -
     df["cohort_month"].dt.year) * 12
    +
    (df["order_month"].dt.month -
     df["cohort_month"].dt.month)
)

# 3. COHORT CUSTOMER MATRIX

cohort_data = df.groupby(
    ["cohort_month", "cohort_index"]
)["customer_id"].nunique().reset_index()

cohort_matrix = cohort_data.pivot(
    index="cohort_month",
    columns="cohort_index",
    values="customer_id"
)

cohort_matrix = cohort_matrix.reindex(
    columns=range(df["cohort_index"].max() + 1)
)

last_month = df["order_month"].max()

# Fill observed months with zero.
# Future unobserved months remain NaN.

for month in cohort_matrix.index:

    observed_months = (
        (last_month.year - month.year) * 12
        + last_month.month - month.month
    )

    for age in cohort_matrix.columns:

        if age <= observed_months:

            if pd.isna(cohort_matrix.loc[month, age]):
                cohort_matrix.loc[month, age] = 0

# 4. CUSTOMER RETENTION MATRIX

cohort_size = cohort_matrix[0]

retention = cohort_matrix.divide(
    cohort_size, axis=0
) * 100

print("\n1. COHORT SUMMARY")

print("Total Customers:",
      df["customer_id"].nunique())

print("Total Cohorts:", len(cohort_matrix))

print("First Cohort:", cohort_matrix.index.min())

print("Last Cohort:", cohort_matrix.index.max())

print("\n2. CUSTOMER RETENTION MATRIX")

print(
    retention.iloc[:, :12]
    .round(2)
    .to_string()
)

# 5. WEIGHTED RETENTION RATES

print("\n3. CUSTOMER RETENTION RATES")

retention_results = []

for month in [1, 3, 6, 12]:

    if month in cohort_matrix.columns:

        eligible = cohort_matrix[month].notna()

        active = cohort_matrix.loc[
            eligible, month
        ].sum()

        eligible_customers = cohort_size[
            eligible
        ].sum()

        rate = (
            active / eligible_customers * 100
            if eligible_customers else np.nan
        )

        retention_results.append({
            "Month": month,
            "Eligible_Customers": eligible_customers,
            "Active_Customers": active,
            "Retention_Percentage": round(rate, 2)
        })

        print(
            f"Month {month} Retention: "
            f"{rate:.2f}%"
        )

retention_summary = pd.DataFrame(
    retention_results
)

# 6. COHORT RETENTION HEATMAP

plt.figure(figsize=(18, 12))

sns.heatmap(
    retention.iloc[:, :12],
    annot=True,
    fmt=".0f",
    cmap="YlGnBu",
    vmin=0,
    vmax=100,
    linewidths=0.3,
    cbar_kws={"label": "Retention (%)"}
)

plt.title(
    "Customer Cohort Retention Analysis",
    fontsize=18,
    fontweight="bold"
)

plt.xlabel("Months Since First Purchase")
plt.ylabel("Customer Acquisition Month")

plt.tight_layout()

plt.savefig(
    output / "cohort_retention_heatmap.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()

# 7. MONTHLY CUSTOMER ACQUISITION

plt.figure(figsize=(14, 6))

cohort_size.plot(
    kind="bar",
    color="#2563EB"
)

plt.title("Monthly Customer Acquisition")
plt.xlabel("Acquisition Month")
plt.ylabel("New Observed Customers")
plt.xticks(rotation=90)

plt.tight_layout()

plt.savefig(
    output / "monthly_customer_acquisition.png",
    dpi=300
)

plt.close()

# 8. SAVE REPORTS

cohort_matrix.to_csv(
    output / "cohort_customer_matrix.csv"
)

retention.round(2).to_csv(
    output / "customer_retention_matrix.csv"
)

retention_summary.to_csv(
    output / "retention_summary.csv",
    index=False
)

print("\nAll Cohort Reports Saved Successfully")
print("COHORT ANALYSIS COMPLETED")