import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from sqlalchemy import create_engine, URL
from getpass import getpass
from pathlib import Path

print("=" * 60)
print("ENTERPRISE SALES - CUSTOMER ANALYSIS")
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

output = Path(__file__).parent / "Customer_Reports"
output.mkdir(exist_ok=True)

# 1. CUSTOMER LEVEL ANALYSIS

customers = df.groupby("customer_id").agg(
    customer_name=("customer_name", "max"),
    total_orders=("order_id", "nunique"),
    lifetime_revenue=("sales", "sum"),
    lifetime_profit=("profit", "sum"),
    total_quantity=("quantity", "sum"),
    first_purchase=("order_date", "min"),
    last_purchase=("order_date", "max")
).reset_index()

customers["average_order_value"] = (
    customers["lifetime_revenue"] /
    customers["total_orders"]
)

total_customers = len(customers)

repeat_customers = (
    customers["total_orders"] > 1
).sum()

one_time_customers = (
    customers["total_orders"] == 1
).sum()

repeat_rate = repeat_customers / total_customers * 100

print("\n1. CUSTOMER BEHAVIOUR")

print("Total Customers:", total_customers)
print("Repeat Customers:", repeat_customers)
print("One-Time Customers:", one_time_customers)
print("Repeat Purchase Rate:", round(repeat_rate, 2), "%")

print(
    "Average Customer Revenue:",
    round(customers["lifetime_revenue"].mean(), 2)
)

# 2. TOP 20 CUSTOMERS

top_customers = customers.nlargest(
    20, "lifetime_revenue"
)

print("\n2. TOP 20 CUSTOMERS")

print(top_customers[
    ["customer_id", "customer_name",
     "total_orders", "lifetime_revenue"]
].to_string(index=False))

# 3. RFM ANALYSIS

reference_date = df["order_date"].max() + pd.Timedelta(days=1)

customers["recency"] = (
    reference_date - customers["last_purchase"]
).dt.days

def ntile_score(data, column, ascending):

    ordered = data.sort_values(
        [column, "customer_id"],
        ascending=[ascending, True]
    )

    scores = pd.Series(
        np.arange(len(ordered)) * 5 //
        len(ordered) + 1,
        index=ordered.index
    )

    return scores

customers["r_score"] = ntile_score(
    customers, "recency", False
)

customers["f_score"] = ntile_score(
    customers, "total_orders", True
)

customers["m_score"] = ntile_score(
    customers, "lifetime_revenue", True
)

conditions = [
    (customers["r_score"] >= 4) &
    (customers["f_score"] >= 4) &
    (customers["m_score"] >= 4),

    (customers["r_score"] <= 2) &
    (customers["f_score"] >= 3),

    (customers["r_score"] <= 2) &
    (customers["f_score"] <= 2),

    customers["f_score"] >= 4,

    customers["r_score"] >= 4
]

groups = [
    "Champions",
    "At Risk",
    "Hibernating",
    "Loyal Customers",
    "Potential Loyalists"
]

customers["customer_segment"] = np.select(
    conditions,
    groups,
    default="Regular Customers"
)

rfm_summary = customers.groupby(
    "customer_segment"
).agg(
    total_customers=("customer_id", "count"),
    total_revenue=("lifetime_revenue", "sum"),
    avg_customer_value=("lifetime_revenue", "mean"),
    avg_recency=("recency", "mean"),
    avg_frequency=("total_orders", "mean")
).round(2)

rfm_summary = rfm_summary.sort_values(
    "total_revenue", ascending=False
)

print("\n3. RFM CUSTOMER SEGMENTATION")
print(rfm_summary.to_string())

# 4. PARETO ANALYSIS

pareto = customers.sort_values(
    "lifetime_revenue",
    ascending=False
).copy()

pareto["customer_pct"] = (
    np.arange(1, len(pareto) + 1) /
    len(pareto) * 100
)

pareto["cumulative_revenue_pct"] = (
    pareto["lifetime_revenue"].cumsum() /
    pareto["lifetime_revenue"].sum() * 100
)

top_20_count = int(np.ceil(total_customers * 0.20))

top_20_share = (
    pareto.head(top_20_count)["lifetime_revenue"].sum() /
    pareto["lifetime_revenue"].sum() * 100
)

print("\n4. PARETO ANALYSIS")
print("Top 20% Customers:", top_20_count)
print("Revenue Contribution:", round(top_20_share, 2), "%")

# 5. CUSTOMER VISUALIZATIONS

plt.figure(figsize=(12, 6))

plt.plot(
    pareto["customer_pct"],
    pareto["cumulative_revenue_pct"],
    color="#2563EB",
    linewidth=3
)

plt.axvline(20, color="red", linestyle="--")
plt.axhline(80, color="green", linestyle="--")

plt.title("Customer Revenue Concentration - Pareto")
plt.xlabel("Cumulative Customers (%)")
plt.ylabel("Cumulative Revenue (%)")
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    output / "customer_pareto.png",
    dpi=300
)

plt.close()

rfm_summary["total_customers"].sort_values().plot(
    kind="barh",
    figsize=(12, 6),
    color="#2563EB"
)

plt.title("RFM Customer Segmentation")
plt.xlabel("Number of Customers")
plt.ylabel("Customer Segment")
plt.tight_layout()

plt.savefig(
    output / "rfm_segmentation.png",
    dpi=300
)

plt.close()

# 6. SAVE REPORTS

customers.to_csv(
    output / "customer_master_analysis.csv",
    index=False
)

top_customers.to_csv(
    output / "top_20_customers.csv",
    index=False
)

rfm_summary.to_csv(
    output / "rfm_summary.csv"
)

pareto.to_csv(
    output / "pareto_analysis.csv",
    index=False
)

print("\nAll Customer Reports Saved Successfully")
print("CUSTOMER ANALYSIS COMPLETED")