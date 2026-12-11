import pandas as pd
import numpy as np
from sqlalchemy import create_engine, URL
from getpass import getpass
from pathlib import Path

print("=" * 60)
print("ENTERPRISE SALES - STATISTICAL ANALYSIS")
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

    columns = [
        "sales", "profit", "quantity",
        "discount", "shipping_cost", "shipping_days"
    ]

    numeric = df[columns]

    print("\n1. STATISTICAL SUMMARY")

    statistics = pd.DataFrame({
        "Mean": numeric.mean(),
        "Median": numeric.median(),
        "Standard_Deviation": numeric.std(),
        "Variance": numeric.var(),
        "Minimum": numeric.min(),
        "Maximum": numeric.max(),
        "Skewness": numeric.skew(),
        "Kurtosis": numeric.kurt()
    }).round(4)

    print(statistics.to_string())

    print("\n2. OUTLIER DETECTION - IQR METHOD")

    outlier_results = []

    for column in columns:

        q1 = df[column].quantile(0.25)
        q3 = df[column].quantile(0.75)

        iqr = q3 - q1

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        outliers = df[
            (df[column] < lower) |
            (df[column] > upper)
        ]

        count = len(outliers)
        percentage = count / len(df) * 100

        outlier_results.append({
            "Column": column,
            "Q1": q1,
            "Q3": q3,
            "IQR": iqr,
            "Lower_Bound": lower,
            "Upper_Bound": upper,
            "Outlier_Count": count,
            "Outlier_Percentage": percentage
        })

        print(
            f"{column}: {count} outliers "
            f"({percentage:.2f}%)"
        )

    outlier_report = pd.DataFrame(
        outlier_results
    ).round(4)

    print("\n3. PEARSON CORRELATION")

    pearson = numeric.corr(
        method="pearson"
    ).round(4)

    print(pearson.to_string())

    print("\n4. SPEARMAN CORRELATION")

    spearman = numeric.corr(
        method="spearman"
    ).round(4)

    print(spearman.to_string())

    print("\n5. PROFITABILITY ANALYSIS")

    profitable = (df["profit"] > 0).sum()
    loss_making = (df["profit"] < 0).sum()
    break_even = (df["profit"] == 0).sum()

    print("Profitable Records:", profitable)
    print("Loss Making Records:", loss_making)
    print("Break Even Records:", break_even)

    print("Loss Making Percentage:",
          round(loss_making / len(df) * 100, 2))

    output = Path(__file__).parent / "Statistical_Reports"

    output.mkdir(exist_ok=True)

    statistics.to_csv(
        output / "statistical_summary.csv"
    )

    outlier_report.to_csv(
        output / "outlier_analysis.csv",
        index=False
    )

    pearson.to_csv(
        output / "pearson_correlation.csv"
    )

    spearman.to_csv(
        output / "spearman_correlation.csv"
    )

    print("\nAll Reports Saved Successfully")
    print("STATISTICAL ANALYSIS COMPLETED")

finally:
    engine.dispose()