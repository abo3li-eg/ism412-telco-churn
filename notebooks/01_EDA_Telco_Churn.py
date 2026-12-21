import os
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import chi2_contingency

warnings.filterwarnings("ignore")

# --- display settings -------------------------------------------------------
pd.set_option("display.width", 120)
pd.set_option("display.max_columns", 30)
pd.set_option("display.float_format", lambda v: f"{v:,.2f}")

# --- chart style ------------------------------------------------------------
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({"figure.dpi": 120, "savefig.dpi": 150, "figure.autolayout": True,
                     "axes.titlesize": 12, "axes.titleweight": "bold"})

# Two colours used everywhere: blue = stayed, red = churned
C_STAY, C_CHURN = "#2E86C1", "#C0392B"

# Folder for the saved charts
FIG = Path("../figures")
FIG.mkdir(exist_ok=True)

print("Libraries loaded.")

DATA_URL = ("https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/"
            "master/data/Telco-Customer-Churn.csv")
CANDIDATES = [Path("../data/Telco-Customer-Churn.csv"),
              Path("data/Telco-Customer-Churn.csv")]

path = next((p for p in CANDIDATES if p.exists()), None)
if path is None:
    path = Path("../data/Telco-Customer-Churn.csv")
    path.parent.mkdir(exist_ok=True)
    pd.read_csv(DATA_URL).to_csv(path, index=False)
    print("Downloaded the dataset from the public source.")

df_raw = pd.read_csv(path)
print(f"File: {path}")
print(f"Rows: {df_raw.shape[0]:,}   Columns: {df_raw.shape[1]}")

df_raw.head()

# Column names, data types and how many non-null values each column has
df_raw.info()

# Statistical summary of the numeric columns
df_raw.describe().T

# Statistical summary of the text columns
df_raw.describe(include="object").T

quality = pd.DataFrame({
    "dtype": df_raw.dtypes.astype(str),
    "missing_values": df_raw.isna().sum(),
    "unique_values": df_raw.nunique(),
})
quality

print("Missing cells in the whole table:", df_raw.isna().sum().sum())
print("Duplicate rows:", df_raw.duplicated().sum())
print("Duplicate customer IDs:", df_raw["customerID"].duplicated().sum())

# TotalCharges is text, so blanks hide from isna(). We look for empty strings.
blank_total = df_raw["TotalCharges"].astype(str).str.strip() == ""
print("\nBlank TotalCharges values:", blank_total.sum())
print("Tenure of those customers:", sorted(df_raw.loc[blank_total, "tenure"].unique()))

# Are there impossible values?
print("\nTenure range:", df_raw["tenure"].min(), "to", df_raw["tenure"].max(), "months")
print("MonthlyCharges range:", df_raw["MonthlyCharges"].min(), "to", df_raw["MonthlyCharges"].max())

df = df_raw.copy()

# 1) TotalCharges: text -> number. The blanks belong to brand-new customers.
df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
df["TotalCharges"] = df["TotalCharges"].fillna(0.0)

# 2) SeniorCitizen: 0/1 -> No/Yes so it reads like the other Yes/No columns
df["SeniorCitizen"] = df["SeniorCitizen"].map({0: "No", 1: "Yes"})

# 3) Target as a number: 1 = churned, 0 = stayed
df["ChurnFlag"] = (df["Churn"] == "Yes").astype(int)

# 4) Tenure bands (months)
df["TenureBand"] = pd.cut(df["tenure"],
                          bins=[-0.1, 6, 12, 24, 36, 48, 60, 72.1],
                          labels=["0-6", "7-12", "13-24", "25-36", "37-48", "49-60", "61-72"])

# 5) Add-on counters
service_cols = ["PhoneService", "MultipleLines", "OnlineSecurity", "OnlineBackup",
                "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"]
protection_cols = ["OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport"]
streaming_cols = ["StreamingTV", "StreamingMovies"]

df["ServiceCount"] = sum((df[c].isin(["Yes", "DSL", "Fiber optic"])).astype(int)
                         for c in service_cols)
df["ProtectionCount"] = sum((df[c] == "Yes").astype(int) for c in protection_cols)
df["StreamingCount"] = sum((df[c] == "Yes").astype(int) for c in streaming_cols)

print("Cleaned. Missing cells now:", df.isna().sum().sum())
df[["tenure", "MonthlyCharges", "TotalCharges", "ServiceCount", "ProtectionCount"]].describe().T

total_customers = len(df)
churned = int(df["ChurnFlag"].sum())
stayed = total_customers - churned
churn_rate = df["ChurnFlag"].mean() * 100

monthly_revenue = df["MonthlyCharges"].sum()
revenue_at_risk = df.loc[df["ChurnFlag"] == 1, "MonthlyCharges"].sum()

print(f"Customers          : {total_customers:,}")
print(f"Churned            : {churned:,}")
print(f"Stayed             : {stayed:,}")
print(f"Churn rate         : {churn_rate:.2f}%")
print(f"Monthly revenue    : ${monthly_revenue:,.2f}")
print(f"Revenue at risk    : ${revenue_at_risk:,.2f}  ({revenue_at_risk/monthly_revenue*100:.1f}% of it)")
print(f"Annualised risk    : ${revenue_at_risk*12:,.2f}")

fig, ax = plt.subplots(figsize=(5, 4))
counts = df["Churn"].value_counts().reindex(["No", "Yes"])
bars = ax.bar(counts.index, counts.values, color=[C_STAY, C_CHURN], width=0.55)
for b, v in zip(bars, counts.values):
    ax.text(b.get_x() + b.get_width() / 2, v + 60, f"{v:,}\n({v/len(df)*100:.1f}%)",
            ha="center", fontweight="bold")
ax.set_ylim(0, counts.max() * 1.22)
ax.set_ylabel("Customers")
ax.set_title("1 in 4 customers left")
fig.savefig(FIG / "fig01_churn_balance.png", bbox_inches="tight", facecolor="white")
plt.show()

compare = df.groupby("Churn").agg(
    customers=("ChurnFlag", "size"),
    avg_tenure=("tenure", "mean"),
    avg_monthly=("MonthlyCharges", "mean"),
    avg_total=("TotalCharges", "mean"),
).round(2)
compare

by_contract = df.groupby("Contract", observed=True).agg(
    customers=("ChurnFlag", "size"),
    churned=("ChurnFlag", "sum"),
    churn_rate=("ChurnFlag", "mean"),
).assign(churn_rate=lambda t: (t.churn_rate * 100).round(2))
by_contract = by_contract.reindex(["Month-to-month", "One year", "Two year"])
by_contract

fig, ax = plt.subplots(figsize=(6.4, 4))
bars = ax.bar(by_contract.index, by_contract["churn_rate"],
              color=[C_CHURN, "#E67E22", "#27AE60"], width=0.55)
for b, v, n in zip(bars, by_contract["churn_rate"], by_contract["customers"]):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center", fontweight="bold")
    ax.text(b.get_x() + b.get_width() / 2, 1.5, f"n={n:,}", ha="center", color="white", fontsize=9)
ax.set_ylabel("Churn rate (%)")
ax.set_ylim(0, by_contract["churn_rate"].max() * 1.18)
ax.set_title("Month-to-month customers churn 15x more than two-year customers")
fig.savefig(FIG / "fig02_churn_by_contract.png", bbox_inches="tight", facecolor="white")
plt.show()

by_tenure = df.groupby("TenureBand", observed=True).agg(
    customers=("ChurnFlag", "size"),
    churned=("ChurnFlag", "sum"),
    churn_rate=("ChurnFlag", "mean"),
).assign(churn_rate=lambda t: (t.churn_rate * 100).round(2))
by_tenure

fig, ax = plt.subplots(figsize=(7, 4))
bars = ax.bar(by_tenure.index.astype(str), by_tenure["churn_rate"], color=C_CHURN, width=0.65)
for b, v in zip(bars, by_tenure["churn_rate"]):
    ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.0f}%", ha="center", fontsize=9, fontweight="bold")
ax.set_xlabel("Tenure band (months with the company)")
ax.set_ylabel("Churn rate (%)")
ax.set_ylim(0, by_tenure["churn_rate"].max() * 1.18)
ax.set_title("Half of new customers leave within six months")
fig.savefig(FIG / "fig03_churn_by_tenure.png", bbox_inches="tight", facecolor="white")
plt.show()

by_internet = df.groupby("InternetService", observed=True).agg(
    customers=("ChurnFlag", "size"),
    churned=("ChurnFlag", "sum"),
    churn_rate=("ChurnFlag", "mean"),
    avg_monthly=("MonthlyCharges", "mean"),
).assign(churn_rate=lambda t: (t.churn_rate * 100).round(2),
         avg_monthly=lambda t: t.avg_monthly.round(2))
by_internet.reindex(["DSL", "Fiber optic", "No"])

by_internet = by_internet.reindex(["DSL", "Fiber optic", "No"])
fig, ax = plt.subplots(figsize=(6, 4))
bars = ax.bar(by_internet.index, by_internet["churn_rate"],
              color=["#5DADE2", C_CHURN, "#27AE60"], width=0.5)
for b, v in zip(bars, by_internet["churn_rate"]):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center", fontweight="bold")
ax.set_ylabel("Churn rate (%)")
ax.set_ylim(0, by_internet["churn_rate"].max() * 1.18)
ax.set_title("Fiber customers churn more than DSL customers")
fig.savefig(FIG / "fig04_churn_by_internet.png", bbox_inches="tight", facecolor="white")
plt.show()

by_payment = df.groupby("PaymentMethod", observed=True).agg(
    customers=("ChurnFlag", "size"),
    churned=("ChurnFlag", "sum"),
    churn_rate=("ChurnFlag", "mean"),
).assign(churn_rate=lambda t: (t.churn_rate * 100).round(2))
by_payment = by_payment.sort_values("churn_rate")
by_payment

fig, ax = plt.subplots(figsize=(7, 4))
ax.barh(by_payment.index, by_payment["churn_rate"], color=C_CHURN, height=0.6)
for i, v in enumerate(by_payment["churn_rate"]):
    ax.text(v + 0.5, i, f"{v:.1f}%", va="center", fontweight="bold")
ax.set_xlabel("Churn rate (%)")
ax.set_xlim(0, by_payment["churn_rate"].max() * 1.2)
ax.set_title("Electronic-check payers churn almost 3x more than card payers")
fig.savefig(FIG / "fig05_churn_by_payment.png", bbox_inches="tight", facecolor="white")
plt.show()

# Churn rate (%) for every contract x internet combination
grid = (df.pivot_table(index="Contract", columns="InternetService",
                       values="ChurnFlag", aggfunc="mean") * 100).round(2)
grid = grid.reindex(["Month-to-month", "One year", "Two year"])[["DSL", "Fiber optic", "No"]]

counts = df.pivot_table(index="Contract", columns="InternetService",
                        values="ChurnFlag", aggfunc="size")
counts = counts.reindex(["Month-to-month", "One year", "Two year"])[["DSL", "Fiber optic", "No"]]

fig, ax = plt.subplots(figsize=(6.6, 3.8))
sns.heatmap(grid, annot=True, fmt=".1f", cmap="Reds", cbar_kws={"label": "churn rate (%)"},
            linewidths=1, ax=ax)
ax.set_title("Churn rate (%) by contract and internet service")
ax.set_xlabel("")
ax.set_ylabel("")
fig.savefig(FIG / "fig05b_contract_internet_grid.png", bbox_inches="tight", facecolor="white")
plt.show()

print("Customer counts behind each cell:")
print(counts)

internet = df[df["InternetService"] != "No"]

by_protection = internet.groupby("ProtectionCount").agg(
    customers=("ChurnFlag", "size"),
    churned=("ChurnFlag", "sum"),
    churn_rate=("ChurnFlag", "mean"),
).assign(churn_rate=lambda t: (t.churn_rate * 100).round(2))
by_protection

fig, ax = plt.subplots(figsize=(6.6, 4))
bars = ax.bar(by_protection.index.astype(str), by_protection["churn_rate"],
              color=C_CHURN, width=0.55)
for b, v, n in zip(bars, by_protection["churn_rate"], by_protection["customers"]):
    ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.1f}%", ha="center", fontweight="bold")
    ax.text(b.get_x() + b.get_width() / 2, 2, f"n={n:,}", ha="center", color="white", fontsize=8.5)
ax.set_xlabel("Protective add-ons held (0-4)")
ax.set_ylabel("Churn rate (%)")
ax.set_ylim(0, by_protection["churn_rate"].max() * 1.2)
ax.set_title("Each protective add-on cuts churn sharply")
fig.savefig(FIG / "fig07b_churn_by_protection.png", bbox_inches="tight", facecolor="white")
plt.show()

demo = []
for col in ["SeniorCitizen", "Partner", "Dependents", "gender"]:
    t = df.groupby(col, observed=True).agg(
        customers=("ChurnFlag", "size"),
        churn_rate=("ChurnFlag", "mean"),
    ).assign(churn_rate=lambda x: (x.churn_rate * 100).round(2))
    t.columns = pd.MultiIndex.from_product([[col], t.columns])
    demo.append(t.T)
demo = pd.concat(demo)
demo

fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
for ax, col in zip(axes, ["SeniorCitizen", "Partner", "Dependents"]):
    t = df.groupby(col, observed=True)["ChurnFlag"].mean().mul(100).round(2)
    bars = ax.bar(t.index.astype(str), t.values, color=[C_STAY, C_CHURN], width=0.5)
    for b, v in zip(bars, t.values):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center", fontweight="bold")
    ax.set_title(col)
    ax.set_ylim(0, t.max() * 1.25)
    if col == "SeniorCitizen":
        ax.set_ylabel("Churn rate (%)")
fig.savefig(FIG / "fig09_demographics.png", bbox_inches="tight", facecolor="white")
plt.show()

chi_rows = []
for col in ["Contract", "InternetService", "PaymentMethod", "TenureBand",
            "SeniorCitizen", "Dependents", "Partner", "gender"]:
    table = pd.crosstab(df[col], df["ChurnFlag"])
    chi2, p, dof, _ = chi2_contingency(table)
    chi_rows.append({"variable": col, "chi_square": round(chi2, 2), "dof": dof,
                     "p_value": f"{p:.2e}", "significant": "yes" if p < 0.05 else "no"})
pd.DataFrame(chi_rows).sort_values("chi_square", ascending=False).reset_index(drop=True)

num_cols = ["tenure", "MonthlyCharges", "TotalCharges", "ServiceCount", "ChurnFlag"]
corr = df[num_cols].corr().round(3)
corr

fig, ax = plt.subplots(figsize=(5.6, 4.4))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1,
            square=True, linewidths=0.5, ax=ax)
ax.set_title("Correlation between the numeric variables")
fig.savefig(FIG / "fig08_correlation.png", bbox_inches="tight", facecolor="white")
plt.show()

# Variance Inflation Factor: how much each numeric predictor is explained by the others
from numpy.linalg import lstsq

# Only the three raw numeric columns. ServiceCount and ProtectionCount are built
# from the categorical columns, so including them would just measure that overlap.
vif_data = df[["tenure", "MonthlyCharges", "TotalCharges"]].astype(float)
vif_data = (vif_data - vif_data.mean()) / vif_data.std()

rows = []
for col in vif_data.columns:
    others = vif_data.drop(columns=col)
    A = np.column_stack([np.ones(len(others)), others.values])
    coef, *_ = lstsq(A, vif_data[col].values, rcond=None)
    resid = vif_data[col].values - A @ coef
    r2 = 1 - (resid ** 2).sum() / ((vif_data[col].values - vif_data[col].mean()) ** 2).sum()
    rows.append({"feature": col, "R_squared_vs_others": round(r2, 3), "VIF": round(1 / (1 - r2), 2)})

pd.DataFrame(rows)

fig, ax = plt.subplots(figsize=(6.5, 4))
sns.kdeplot(data=df, x="MonthlyCharges", hue="Churn", fill=True, common_norm=False,
            palette={"No": C_STAY, "Yes": C_CHURN}, alpha=0.45, ax=ax)
ax.set_xlabel("Monthly charges (USD)")
ax.set_title("Churners cluster at higher monthly prices")
fig.savefig(FIG / "fig06_charges_distribution.png", bbox_inches="tight", facecolor="white")
plt.show()

rows = []
for col in ["Contract", "InternetService", "PaymentMethod", "TenureBand", "ProtectionCount",
            "SeniorCitizen", "Partner", "Dependents", "PaperlessBilling", "gender"]:
    rates = df.groupby(col, observed=True)["ChurnFlag"].mean() * 100
    rows.append({"variable": col, "lowest_group": round(rates.min(), 1),
                 "highest_group": round(rates.max(), 1),
                 "gap_points": round(rates.max() - rates.min(), 1)})

separation = pd.DataFrame(rows).sort_values("gap_points", ascending=False).reset_index(drop=True)
separation

# 1) Clean flat file for Phase 4
out = Path("../data/telco_clean.csv")
df.drop(columns=["Churn"]).to_csv(out, index=False)
print(f"Saved {out}  ({len(df):,} rows, {df.shape[1]} columns)")

# 2) Star schema for Power BI: one fact table and three dimension tables
pbi = Path("../dashboard/powerbi_data")
pbi.mkdir(parents=True, exist_ok=True)

fact = pd.DataFrame({
    "CustomerKey": df["customerID"],
    "tenure": df["tenure"],
    "MonthlyCharges": df["MonthlyCharges"].round(2),
    "TotalCharges": df["TotalCharges"].round(2),
    "ChurnFlag": df["ChurnFlag"],
    "Churn": df["Churn"],
    "TenureBand": df["TenureBand"].astype(str),
    "ServiceCount": df["ServiceCount"],
})
fact.to_csv(pbi / "Fact_Churn.csv", index=False)

dim_customer = df[["customerID", "gender", "SeniorCitizen", "Partner", "Dependents",
                   "Contract", "PaperlessBilling", "PaymentMethod", "InternetService"]].copy()
dim_customer.columns = ["CustomerKey"] + list(dim_customer.columns[1:])
dim_customer.to_csv(pbi / "Dim_Customer.csv", index=False)

dim_service = df[["customerID"] + service_cols].copy()
dim_service.columns = ["CustomerKey"] + service_cols
dim_service.to_csv(pbi / "Dim_Service.csv", index=False)

dim_tenure = pd.DataFrame({
    "TenureBand": ["0-6", "7-12", "13-24", "25-36", "37-48", "49-60", "61-72"],
    "BandOrder": range(1, 8),
    "LowerBound": [0, 7, 13, 25, 37, 49, 61],
    "UpperBound": [6, 12, 24, 36, 48, 60, 72],
})
dim_tenure.to_csv(pbi / "Dim_TenureBand.csv", index=False)

for f in sorted(pbi.glob("*.csv")):
    print(f"{f.name:24s} {sum(1 for _ in open(f))-1:>6,} rows")