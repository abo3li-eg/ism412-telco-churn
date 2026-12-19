# Predicting Customer Churn for a Telecom Company

ISM 412 Business Intelligence practical project

Predicting which telecom customers are about to leave, and what the company can do about it.

**Ahmed Ali Ahmed Abdelmohsen** — ID 202204931
Faculty of Computers and Information, Information Systems Department, October 6 University
Course: ISM 412 — Business Intelligence

---

## The problem

A subscription telecom company loses about a quarter of its customers. This project predicts **which
customers will churn** from what the company already knows about them, so the retention team can spend its
limited budget on the right people instead of discounting everyone.

- **Machine learning topic:** classification (binary)
- **Techniques compared:** Logistic Regression, Random Forest, Gradient Boosting
- **Dataset:** IBM Telco Customer Churn — 7,043 customers, 21 columns, public and free

## Headline results

| Metric | Value |
|---|---|
| Customers analysed | 7,043 |
| Churned customers | 1,869 |
| Churn rate | 26.54% |
| Monthly revenue at risk | $139,130.85 (30.5% of monthly revenue) |
| Best model | Gradient Boosting |
| ROC-AUC / PR-AUC / F1 | 0.8452 / 0.6576 / 0.6206 |
| Churn rate in the highest-risk decile | 76.6% (2.9x the average) |
| Share of all churners in the top 20% of risk | 51.3% |

## What is in this repository

```
├── data/
│   ├── Telco-Customer-Churn.csv      raw public dataset (7,043 rows)
│   ├── telco_clean.csv               cleaned output of the EDA notebook
│   └── data_dictionary.md            every column explained
├── notebooks/
│   ├── 01_EDA_Telco_Churn.ipynb      Phase 2 — exploration, cleaning, 7 analysis questions
│   └── 02_Modeling_Telco_Churn.ipynb Phase 4 — 3 models, 6 metrics, model comparison
├── dashboard/
│   ├── powerbi_data/                 4 CSV files for the star schema
│   ├── DAX_measures.md               all 13 measures, copy-paste ready
│   ├── BUILD_GUIDE.md                how to build the .pbix, step by step
│   └── dashboard_design.png          design mockup of the page
├── docs/
│   ├── ISM412-BI-Project-Report.pdf       full documentation (Phases 1-5)
│   ├── PowerBI-Build-Pack.pdf             dashboard build pack
│   └── ISM412-Discussion-Guide-AR.pdf     Arabic explanation + expected questions
├── figures/                          every chart the notebooks produce
├── results/                          metrics, cross-validation, lift, top-50 at-risk list
├── requirements.txt
└── README.md
```

## How to run it

```bash
pip install -r requirements.txt
cd notebooks
jupyter notebook 01_EDA_Telco_Churn.ipynb        # Run All
jupyter notebook 02_Modeling_Telco_Churn.ipynb   # Run All
```

Both notebooks are saved with their outputs, so you can read them on GitHub without running anything. If the
CSV in `data/` is missing, the notebook downloads it from the public source automatically.

## The dashboard

Phase 3 is a Power BI dashboard. Power BI Desktop only runs on Windows, so this repository contains the
complete build pack instead of the finished `.pbix`: the data prepared as a star schema, all DAX measures, the
page layout in pixels, and a step-by-step guide. `dashboard_design.png` is a **design mockup**, not a Power BI
export. After building the file, save it as `dashboard/dashboard.pbix` and the screenshot as
`dashboard/dashboard.png`.

## Data source

IBM sample data set, Telco Customer Churn, distributed in the IBM GitHub repository
[`IBM/telco-customer-churn-on-icp4d`](https://github.com/IBM/telco-customer-churn-on-icp4d) and mirrored on
[Kaggle](https://www.kaggle.com/datasets/blastchar/telco-customer-churn). Public, no login, no payment.

## What the analysis found

1. **The contract is the strongest signal.** Month-to-month customers churn at 42.71%, two-year customers at
   2.83%. Month-to-month is 55% of the base but 89% of the churners.
2. **Churn is decided in the first year.** 52.94% churn in months 0-6, 6.61% after five years.
3. **Fiber and electronic check are the risky product and the risky payment method.** Fiber +
   month-to-month together churn at 54.61%.
4. **Protective add-ons cut churn sharply.** Among internet customers, churn falls from 56.7% with none of the
   four add-ons to 5.3% with all four.
5. **Demographics matter only weakly.** Gender makes no practical difference.

## Limitations

Single snapshot with no dates, so this measures association rather than causation. No usage, complaint or
competitor data. Public sample rather than live company data, so the method transfers but the exact
percentages would not.

---

### ملخص بالعربي

المشروع بيتوقع العملاء اللي على وشك يسيبوا شركة اتصالات، على بيانات ٧٠٤٣ عميل. نسبة الشيرن ٢٦.٥٤٪ (١٨٦٩ عميل)
والإيراد الشهري المعرّض للخطر ١٣٩١٣١ دولار. أقوى عامل هو نوع التعاقد (شهري ٤٢.٧١٪ مقابل ٢.٨٣٪ للسنتين)، وبعده مدة
البقاء، وبعدهم نوع خدمة الإنترنت. اتدرّب ٣ موديلات واختير Gradient Boosting بـ ROC-AUC ٠.٨٤٥. أعلى ١٠٪ من العملاء
حسب الخطر نسبة الشيرن فيهم ٧٦.٦٪ — يعني ٢.٩ مرة المتوسط.
