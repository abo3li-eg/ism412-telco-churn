# Data dictionary — Telco Customer Churn

7,043 rows, 21 columns, one row per customer.
Source: IBM sample data set, `IBM/telco-customer-churn-on-icp4d`.

| Column | Type | Values / range | Notes |
|---|---|---|---|
| customerID | text | unique code | Dropped before modelling — a random label |
| gender | category | Female / Male | |
| SeniorCitizen | 0/1 | 0, 1 | Converted to No / Yes during cleaning |
| Partner | category | Yes / No | Whether the customer has a partner |
| Dependents | category | Yes / No | Whether the customer has dependents |
| tenure | integer | 0 – 72 | Months with the company |
| PhoneService | category | Yes / No | |
| MultipleLines | category | Yes / No / No phone service | |
| InternetService | category | DSL / Fiber optic / No | |
| OnlineSecurity | category | Yes / No / No internet service | Protective add-on |
| OnlineBackup | category | Yes / No / No internet service | Protective add-on |
| DeviceProtection | category | Yes / No / No internet service | Protective add-on |
| TechSupport | category | Yes / No / No internet service | Protective add-on |
| StreamingTV | category | Yes / No / No internet service | Entertainment add-on |
| StreamingMovies | category | Yes / No / No internet service | Entertainment add-on |
| Contract | category | Month-to-month / One year / Two year | The strongest predictor in the data |
| PaperlessBilling | category | Yes / No | |
| PaymentMethod | category | Electronic check / Mailed check / Bank transfer (automatic) / Credit card (automatic) | |
| MonthlyCharges | decimal | 18.25 – 118.75 | USD per month |
| TotalCharges | text → decimal | 0 – 8,684.80 | **Arrived as text with 11 blanks.** All 11 have tenure = 0, so they were set to 0 |
| Churn | category | Yes / No | The target |

## Engineered columns (added during cleaning)

| Column | Definition | Why |
|---|---|---|
| ChurnFlag | 1 if Churn = Yes, else 0 | Models and averages need a number |
| TenureBand | tenure binned into 0-6, 7-12, 13-24, 25-36, 37-48, 49-60, 61-72 | Makes the churn pattern visible |
| ServiceCount | count of the 8 service columns that are active | Summarises how much the customer subscribes to |
| ProtectionCount | count of OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport = Yes | The four protective add-ons |
| StreamingCount | count of StreamingTV, StreamingMovies = Yes | Entertainment add-ons |

## Class balance

1,869 churned (26.54%) against 5,174 retained (73.46%). About 3 to 1, which is why accuracy is not used as the
main metric.
