# Building the Power BI dashboard

The full illustrated guide is `docs/PowerBI-Build-Pack.pdf`. This file is the short version.

## Before you start

- Windows 10 or 11 (Power BI Desktop does not run on a phone or a Mac)
- Power BI Desktop, free from the Microsoft Store
- About 60 minutes
- The four files in `dashboard/powerbi_data/`

## The five steps

1. **Import** — Get data → Text/CSV → load `Fact_Churn.csv`, then the other three. Check `Fact_Churn` shows
   7,043 rows and that `tenure`, `MonthlyCharges`, `TotalCharges`, `ChurnFlag` are numeric (123 icon, not ABC).
2. **Relate** — Model view. Drag `Dim_Customer[CustomerKey]` → `Fact_Churn[CustomerKey]`, same for
   `Dim_Service`, and `Dim_TenureBand[TenureBand]` → `Fact_Churn[TenureBand]`. Each must be *one to many*,
   single direction, arrow pointing at the fact table.
3. **Measure** — create the 13 measures in `DAX_measures.md`.
4. **Build** — canvas 16:9, then place the visuals using the position table in the PDF (section 5).
5. **Export** — Save as `dashboard.pbix`, then Win+Shift+S to capture the page as `dashboard.png`.

## The one setting people forget

Power BI sorts the tenure bands alphabetically ("0-6, 13-24, 25-36, 61-72, 7-12"). Fix it:
Data pane → `Dim_TenureBand` → select `TenureBand` → **Column tools → Sort by column → BandOrder**.

## Status

The data model, measures and layout are complete and the numbers are verified against the notebooks.
The `.pbix` file itself has not been built — Power BI Desktop needs Windows and this project was prepared
without one. `dashboard_design.png` is the dashboard the team built in Power BI.
