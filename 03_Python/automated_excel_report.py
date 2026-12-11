import pandas as pd
import numpy as np

from sqlalchemy import create_engine, URL
from getpass import getpass
from pathlib import Path

from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.utils import get_column_letter

print("=" * 60)
print("ENTERPRISE SALES - AUTOMATED EXCEL REPORT")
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

    kpi = pd.read_sql(
        "SELECT * FROM vw_business_kpi",
        engine
    )
finally:
    engine.dispose()

df["order_date"] = pd.to_datetime(df["order_date"])
df["year"] = df["order_date"].dt.year
df["month"] = df["order_date"].dt.month

base = Path(__file__).parent

output = base / "Excel_Reports"
output.mkdir(exist_ok=True)

file_path = output / "Enterprise_Sales_Report.xlsx"


# 1. EXECUTIVE SUMMARY

summary = kpi.T.reset_index()
summary.columns = ["KPI", "Value"]


# 2. YEARLY SALES ANALYSIS

yearly = df.groupby("year").agg(
    revenue=("sales", "sum"),
    profit=("profit", "sum"),
    orders=("order_id", "nunique")
).reset_index()

yearly["yoy_growth_pct"] = (
    yearly["revenue"].pct_change() * 100
)

yearly["profit_margin_pct"] = (
    yearly["profit"] / yearly["revenue"] * 100
)


# 3. MONTHLY SALES ANALYSIS

monthly = df.groupby("month").agg(
    revenue=("sales", "sum"),
    profit=("profit", "sum"),
    orders=("order_id", "nunique")
).reset_index()

monthly["month_name"] = pd.to_datetime(
    monthly["month"].astype(str),
    format="%m"
).dt.month_name()


# 4. REUSABLE BUSINESS ANALYSIS FUNCTION

def performance_report(column):

    result = df.groupby(column).agg(
        revenue=("sales", "sum"),
        profit=("profit", "sum"),
        orders=("order_id", "nunique"),
        customers=("customer_id", "nunique"),
        quantity=("quantity", "sum")
    ).reset_index()

    result["profit_margin_pct"] = (
        result["profit"] /
        result["revenue"].replace(0, np.nan) * 100
    )

    return result.sort_values(
        "revenue",
        ascending=False
    )


category = performance_report("category")
region = performance_report("region")
country = performance_report("country")
segment = performance_report("segment")


# 5. DISCOUNT ANALYSIS

df["discount_group"] = pd.cut(
    df["discount"],
    bins=[-0.000001, 0, 0.10, 0.30, 0.50, 1],
    labels=[
        "No Discount",
        "Low Discount",
        "Medium Discount",
        "High Discount",
        "Very High Discount"
    ]
)

discount = df.groupby(
    "discount_group",
    observed=True
).agg(
    total_records=("row_id", "count"),
    average_discount=("discount", "mean"),
    revenue=("sales", "sum"),
    profit=("profit", "sum")
).reset_index()

discount["average_discount_pct"] = (
    discount.pop("average_discount") * 100
)

discount["profit_margin_pct"] = (
    discount["profit"] /
    discount["revenue"].replace(0, np.nan) * 100
)


# 6. SHIPPING PERFORMANCE

shipping = df.groupby("ship_mode").agg(
    orders=("order_id", "nunique"),
    average_shipping_days=("shipping_days", "mean"),
    total_shipping_cost=("shipping_cost", "sum"),
    revenue=("sales", "sum"),
    profit=("profit", "sum")
).reset_index()

shipping = shipping.sort_values(
    "average_shipping_days"
)


# 7. IMPORT PREVIOUS PYTHON REPORTS

rfm = pd.read_csv(
    base / "Customer_Reports" / "rfm_summary.csv"
)

retention = pd.read_csv(
    base / "Cohort_Reports" / "retention_summary.csv"
)

statistics = pd.read_csv(
    base / "Statistical_Reports" / "statistical_summary.csv"
)

statistics = statistics.rename(
    columns={"Unnamed: 0": "Metric"}
)


# 8. PREPARE EXCEL SHEETS

sheets = {
    "Executive Summary": summary,
    "Yearly Growth": yearly,
    "Monthly Sales": monthly,
    "Category Performance": category,
    "Regional Performance": region,
    "Country Performance": country,
    "Customer Segments": segment,
    "RFM Analysis": rfm,
    "Discount Analysis": discount,
    "Shipping Performance": shipping,
    "Customer Retention": retention,
    "Statistical Summary": statistics
}


# 9. CREATE PROFESSIONAL EXCEL WORKBOOK

with pd.ExcelWriter(
    file_path,
    engine="openpyxl"
) as writer:

    for name, data in sheets.items():

        data.round(2).to_excel(
            writer,
            sheet_name=name,
            index=False
        )

        ws = writer.sheets[name]

        ws.freeze_panes = "B2"
        ws.auto_filter.ref = ws.dimensions
        ws.sheet_view.showGridLines = False

        ws.sheet_properties.tabColor = "2563EB"

        # Header formatting

        for cell in ws[1]:

            cell.font = Font(
                bold=True,
                color="FFFFFF",
                size=11
            )

            cell.fill = PatternFill(
                "solid",
                fgColor="17365D"
            )

            cell.alignment = Alignment(
                horizontal="center",
                vertical="center"
            )

        ws.row_dimensions[1].height = 28

        # Body formatting

        for row in ws.iter_rows(min_row=2):

            for cell in row:

                cell.font = Font(
                    name="Calibri",
                    size=11
                )

                if cell.row % 2 == 0:
                    cell.fill = PatternFill(
                        "solid",
                        fgColor="EAF2F8"
                    )

                if isinstance(cell.value, float):
                    cell.number_format = "#,##0.00"

                elif isinstance(cell.value, int):
                    cell.number_format = "#,##0"

        # Automatic column width

        for column in ws.columns:

            length = max(
                len(str(cell.value))
                if cell.value is not None else 0
                for cell in column
            )

            letter = get_column_letter(
                column[0].column
            )

            ws.column_dimensions[letter].width = min(
                max(length + 4, 15), 45
            )

        # Profitability conditional formatting

        for cell in ws[1]:

            if str(cell.value).lower() in [
                "profit",
                "profit_margin_pct",
                "total_profit"
            ]:

                letter = cell.column_letter

                ws.conditional_formatting.add(
                    f"{letter}2:{letter}{ws.max_row}",
                    ColorScaleRule(
                        start_type="min",
                        start_color="F87171",
                        mid_type="num",
                        mid_value=0,
                        mid_color="FFFFFF",
                        end_type="max",
                        end_color="4ADE80"
                    )
                )

        print("Created Sheet:", name)

    # 10. YEARLY REVENUE CHART

    ws = writer.sheets["Yearly Growth"]

    chart = LineChart()
    chart.title = "Yearly Revenue Growth"
    chart.y_axis.title = "Revenue"
    chart.x_axis.title = "Year"

    chart.add_data(
        Reference(
            ws,
            min_col=2,
            min_row=1,
            max_row=ws.max_row
        ),
        titles_from_data=True
    )

    chart.set_categories(
        Reference(
            ws,
            min_col=1,
            min_row=2,
            max_row=ws.max_row
        )
    )

    chart.style = 13
    chart.width = 20
    chart.height = 10

    ws.add_chart(chart, "H2")

    # 11. CATEGORY PERFORMANCE CHART

    ws = writer.sheets["Category Performance"]

    chart = BarChart()
    chart.title = "Category Revenue and Profit"
    chart.y_axis.title = "Amount"

    chart.add_data(
        Reference(
            ws,
            min_col=2,
            max_col=3,
            min_row=1,
            max_row=ws.max_row
        ),
        titles_from_data=True
    )

    chart.set_categories(
        Reference(
            ws,
            min_col=1,
            min_row=2,
            max_row=ws.max_row
        )
    )

    chart.style = 10
    chart.width = 20
    chart.height = 10

    ws.add_chart(chart, "I2")

print("\nTotal Records Analyzed:", len(df))
print("Total Excel Sheets:", len(sheets))
print("Excel Report Saved:", file_path)
print("AUTOMATED EXCEL REPORT COMPLETED")