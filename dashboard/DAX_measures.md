# DAX measures — copy and paste into Power BI

Create each one with: **Data pane → right-click `Fact_Churn` → New measure**, then paste the formula.
Set the format in the **Measure tools** ribbon afterwards.

| # | Measure name | DAX | Format |
|---|---|---|---|
| 1 | Total Customers | `Total Customers = COUNTROWS ( Fact_Churn )` | Whole number |
| 2 | Churned Customers | `Churned Customers = CALCULATE ( [Total Customers], Fact_Churn[ChurnFlag] = 1 )` | Whole number |
| 3 | Retained Customers | `Retained Customers = [Total Customers] - [Churned Customers]` | Whole number |
| 4 | Churn Rate | `Churn Rate = DIVIDE ( [Churned Customers], [Total Customers] )` | Percentage, 2 dp |
| 5 | Monthly Revenue | `Monthly Revenue = SUM ( Fact_Churn[MonthlyCharges] )` | Currency, 2 dp |
| 6 | Revenue at Risk | `Revenue at Risk = CALCULATE ( [Monthly Revenue], Fact_Churn[ChurnFlag] = 1 )` | Currency, 2 dp |
| 7 | Revenue at Risk % | `Revenue at Risk % = DIVIDE ( [Revenue at Risk], [Monthly Revenue] )` | Percentage, 1 dp |
| 8 | Revenue at Risk (Year) | `Revenue at Risk (Year) = [Revenue at Risk] * 12` | Currency, 0 dp |
| 9 | Avg Monthly Charges | `Avg Monthly Charges = AVERAGE ( Fact_Churn[MonthlyCharges] )` | Currency, 2 dp |
| 10 | Avg Tenure | `Avg Tenure = AVERAGE ( Fact_Churn[tenure] )` | Decimal, 1 dp |
| 11 | Avg Charges Churned | `Avg Charges Churned = CALCULATE ( [Avg Monthly Charges], Fact_Churn[ChurnFlag] = 1 )` | Currency, 2 dp |
| 12 | Avg Charges Retained | `Avg Charges Retained = CALCULATE ( [Avg Monthly Charges], Fact_Churn[ChurnFlag] = 0 )` | Currency, 2 dp |
| 13 | Churn vs Average | `Churn vs Average = [Churn Rate] - CALCULATE ( [Churn Rate], ALL ( Fact_Churn ) )` | Percentage, 2 dp |

## Optional: risk band

```
Risk Band =
SWITCH ( TRUE (),
    [Churn Rate] >= 0.35, "High risk",
    [Churn Rate] >= 0.20, "Medium risk",
    "Low risk"
)
```

## Expected values (check your build against these)

| Measure | Value |
|---|---|
| Total Customers | 7,043 |
| Churned Customers | 1,869 |
| Churn Rate | 26.54% |
| Monthly Revenue | $456,116.60 |
| Revenue at Risk | $139,130.85 |
| Revenue at Risk % | 30.5% |
| Avg Monthly Charges | $64.76 |
| Avg Tenure | 32.4 months |

If a card does not match, the problem is almost always a missing relationship or a column typed as text.
