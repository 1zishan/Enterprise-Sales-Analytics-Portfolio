import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from sqlalchemy import create_engine, URL
from getpass import getpass
from pathlib import Path
from matplotlib.ticker import FuncFormatter

print("=" * 60)
print("ENTERPRISE SALES - DATA VISUALIZATION")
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
df["year"] = df["order_date"].dt.year
df["month"] = df["order_date"].dt.month

output = Path(__file__).parent / "Visualizations"
output.mkdir(exist_ok=True)

sns.set_theme(style="whitegrid")

plt.rcParams.update({
    "figure.figsize": (12, 6),
    "axes.titlesize": 16,
    "axes.labelsize": 12,
    "font.size": 11
})

def save_chart(filename):
    plt.tight_layout()
    plt.savefig(
        output / filename,
        dpi=300,
        bbox_inches="tight"
    )
    plt.close()
    print("Saved:", filename)


# 1. YEARLY REVENUE TREND

yearly = df.groupby("year")["sales"].sum()

plt.figure()
plt.plot(
    yearly.index,
    yearly.values,
    marker="o",
    linewidth=3,
    color="#2563EB"
)

plt.title("Yearly Revenue Trend")
plt.xlabel("Year")
plt.ylabel("Revenue")
plt.xticks(yearly.index)

plt.gca().yaxis.set_major_formatter(
    FuncFormatter(lambda x, p: f"{x/1e6:.1f}M")
)

save_chart("01_yearly_revenue.png")


# 2. MONTHLY SALES TREND

monthly = df.groupby("month")["sales"].sum()

months = [
    "Jan", "Feb", "Mar", "Apr",
    "May", "Jun", "Jul", "Aug",
    "Sep", "Oct", "Nov", "Dec"
]

plt.figure()
plt.bar(
    months,
    monthly.reindex(range(1, 13)).values,
    color="#0891B2"
)

plt.title("Monthly Sales and Seasonality")
plt.xlabel("Month")
plt.ylabel("Revenue")

save_chart("02_monthly_sales.png")


# 3. CATEGORY SALES AND PROFIT

category = df.groupby("category")[
    ["sales", "profit"]
].sum()

category.plot(
    kind="bar",
    color=["#2563EB", "#16A34A"],
    figsize=(12, 6)
)

plt.title("Category-wise Revenue and Profit")
plt.xlabel("Category")
plt.ylabel("Amount")
plt.xticks(rotation=0)

save_chart("03_category_performance.png")


# 4. TOP 10 COUNTRIES

countries = (
    df.groupby("country")["sales"]
    .sum()
    .nlargest(10)
    .sort_values()
)

plt.figure()
countries.plot(
    kind="barh",
    color="#7C3AED"
)

plt.title("Top 10 Countries by Revenue")
plt.xlabel("Revenue")
plt.ylabel("Country")

save_chart("04_top_countries.png")


# 5. CUSTOMER SEGMENT ANALYSIS

segments = df.groupby("segment")["sales"].sum()

plt.figure()
plt.pie(
    segments.values,
    labels=segments.index,
    autopct="%1.1f%%",
    startangle=90,
    colors=["#2563EB", "#14B8A6", "#F59E0B"],
    wedgeprops={"width": 0.45}
)

plt.title("Revenue by Customer Segment")

save_chart("05_customer_segments.png")


# 6. DISCOUNT VS PROFIT

plt.figure()

sns.scatterplot(
    data=df,
    x="discount",
    y="profit",
    alpha=0.25,
    color="#DC2626",
    s=15
)

plt.axhline(
    0,
    color="black",
    linestyle="--"
)

plt.title("Discount vs Profit")
plt.xlabel("Discount")
plt.ylabel("Profit")

save_chart("06_discount_vs_profit.png")


# 7. CORRELATION HEATMAP

numeric_columns = [
    "sales",
    "profit",
    "quantity",
    "discount",
    "shipping_cost",
    "shipping_days"
]

correlation = df[numeric_columns].corr()

plt.figure(figsize=(10, 8))

sns.heatmap(
    correlation,
    annot=True,
    fmt=".2f",
    cmap="coolwarm",
    center=0,
    vmin=-1,
    vmax=1,
    square=True
)

plt.title("Pearson Correlation Heatmap")

save_chart("07_correlation_heatmap.png")


# 8. SALES DISTRIBUTION

plt.figure()

sns.histplot(
    np.log10(df.loc[df["sales"] > 0, "sales"]),
    bins=50,
    kde=True,
    color="#2563EB"
)

plt.title("Sales Distribution - Log Scale")
plt.xlabel("Log10 Sales")
plt.ylabel("Frequency")

save_chart("08_sales_distribution.png")


# 9. PROFIT OUTLIER ANALYSIS

plt.figure()

sns.boxplot(
    data=df,
    x="category",
    y="profit",
    color="#93C5FD"
)

plt.title("Profit Distribution and Outliers")
plt.xlabel("Category")
plt.ylabel("Profit")

save_chart("09_profit_outliers.png")


# 10. SHIPPING PERFORMANCE

shipping = (
    df.groupby("ship_mode")["shipping_days"]
    .mean()
    .sort_values()
)

plt.figure()

shipping.plot(
    kind="barh",
    color="#0D9488"
)

plt.title("Average Shipping Days by Mode")
plt.xlabel("Average Shipping Days")
plt.ylabel("Shipping Mode")

save_chart("10_shipping_performance.png")


print("\nTotal Records Analyzed:", len(df))
print("Total Charts Generated: 10")
print("Charts Location:", output)
print("DATA VISUALIZATION COMPLETED")