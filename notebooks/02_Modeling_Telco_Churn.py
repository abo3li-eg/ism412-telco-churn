import os
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_validate
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, average_precision_score, confusion_matrix,
                             classification_report, roc_curve, precision_recall_curve)
from sklearn.inspection import permutation_importance
from sklearn.utils.class_weight import compute_sample_weight

warnings.filterwarnings("ignore")
SEED = 42          # fixed seed so the results are reproducible
np.random.seed(SEED)

pd.set_option("display.width", 130)
pd.set_option("display.float_format", lambda v: f"{v:,.3f}")
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({"figure.dpi": 120, "savefig.dpi": 150, "figure.autolayout": True,
                     "axes.titlesize": 12, "axes.titleweight": "bold"})

C_STAY, C_CHURN = "#2E86C1", "#C0392B"
COLORS = {"Logistic Regression": "#2E86C1",
          "Random Forest": "#27AE60",
          "Gradient Boosting": "#8E44AD"}

FIG = Path("../figures")
RES = Path("../results")
FIG.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)
print("Ready.")

clean_path = Path("../data/telco_clean.csv")

if clean_path.exists():
    df = pd.read_csv(clean_path)
    print("Loaded the clean file from Phase 2.")
else:
    raw = Path("../data/Telco-Customer-Churn.csv")
    if not raw.exists():
        raw.parent.mkdir(exist_ok=True)
        pd.read_csv("https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/"
                    "master/data/Telco-Customer-Churn.csv").to_csv(raw, index=False)
    df = pd.read_csv(raw)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0.0)
    df["SeniorCitizen"] = df["SeniorCitizen"].map({0: "No", 1: "Yes"})
    df["ChurnFlag"] = (df["Churn"] == "Yes").astype(int)
    df["TenureBand"] = pd.cut(df["tenure"], bins=[-0.1, 6, 12, 24, 36, 48, 60, 72.1],
                              labels=["0-6", "7-12", "13-24", "25-36", "37-48", "49-60", "61-72"])
    service_cols = ["PhoneService", "MultipleLines", "OnlineSecurity", "OnlineBackup",
                    "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"]
    df["ServiceCount"] = sum((df[c].isin(["Yes", "DSL", "Fiber optic"])).astype(int)
                             for c in service_cols)
    df["ProtectionCount"] = sum((df[c] == "Yes").astype(int)
                                for c in ["OnlineSecurity", "OnlineBackup",
                                          "DeviceProtection", "TechSupport"])
    df["StreamingCount"] = sum((df[c] == "Yes").astype(int)
                               for c in ["StreamingTV", "StreamingMovies"])
    df.drop(columns=["Churn"]).to_csv(clean_path, index=False)
    print("Rebuilt the clean file from the raw CSV.")

print(f"Rows: {len(df):,}   Columns: {df.shape[1]}")
df[["tenure", "MonthlyCharges", "TotalCharges", "ChurnFlag"]].describe().T

TARGET = "ChurnFlag"
DROP = ["customerID", "TenureBand", TARGET]

X = df.drop(columns=DROP)
y = df[TARGET]

numeric_features = ["tenure", "MonthlyCharges", "TotalCharges", "ServiceCount",
                    "ProtectionCount", "StreamingCount"]
categorical_features = [c for c in X.columns if c not in numeric_features]

print(f"{len(numeric_features)} numeric features and {len(categorical_features)} categorical features")
print("Numeric   :", numeric_features)
print("Categorical:", categorical_features)
print(f"\nTarget balance: {y.mean()*100:.2f}% churn  ({int(y.sum()):,} of {len(y):,})")

preprocessor = ColumnTransformer(transformers=[
    ("num", StandardScaler(), numeric_features),
    ("cat", OneHotEncoder(handle_unknown="ignore", drop="if_binary"), categorical_features),
])
preprocessor

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, stratify=y, random_state=SEED)

print(f"Training rows: {len(X_train):,}   churn rate {y_train.mean()*100:.2f}%")
print(f"Test rows    : {len(X_test):,}   churn rate {y_test.mean()*100:.2f}%")

sample_weight_train = compute_sample_weight("balanced", y_train)

print("Weight of a staying customer :", round(sample_weight_train[y_train == 0][0], 3))
print("Weight of a churning customer:", round(sample_weight_train[y_train == 1][0], 3))

def evaluate(name, model, X_test, y_test, threshold=0.5):
    """Fit is done outside; this measures a fitted model and returns a row."""
    proba = model.predict_proba(X_test)[:, 1]
    pred = (proba >= threshold).astype(int)
    return {
        "Model": name,
        "Accuracy": accuracy_score(y_test, pred),
        "Precision": precision_score(y_test, pred),
        "Recall": recall_score(y_test, pred),
        "F1": f1_score(y_test, pred),
        "ROC_AUC": roc_auc_score(y_test, proba),
        "PR_AUC": average_precision_score(y_test, proba),
    }, proba, pred

lr = Pipeline([
    ("prep", preprocessor),
    ("model", LogisticRegression(max_iter=2000, C=1.0,
                                 class_weight="balanced", random_state=SEED)),
])
lr.fit(X_train, y_train)

row_lr, proba_lr, pred_lr = evaluate("Logistic Regression", lr, X_test, y_test)
print(classification_report(y_test, pred_lr, target_names=["Stayed", "Churned"], digits=3))

# The coefficients, converted to odds ratios: how much each factor multiplies the odds of churn
feature_names = [f.split("__")[1] for f in lr.named_steps["prep"].get_feature_names_out()]
coefs = (pd.DataFrame({"feature": feature_names,
                       "coefficient": lr.named_steps["model"].coef_[0]})
         .assign(odds_ratio=lambda t: np.exp(t.coefficient).round(3))
         .sort_values("coefficient", ascending=False))

print("Factors that INCREASE churn risk:")
display(coefs.head(8).reset_index(drop=True))
print("Factors that REDUCE churn risk:")
display(coefs.tail(8).sort_values("coefficient").reset_index(drop=True))

rf = Pipeline([
    ("prep", preprocessor),
    ("model", RandomForestClassifier(n_estimators=400, min_samples_leaf=2,
                                     class_weight="balanced_subsample",
                                     random_state=SEED, n_jobs=-1)),
])
rf.fit(X_train, y_train)

row_rf, proba_rf, pred_rf = evaluate("Random Forest", rf, X_test, y_test)
print(classification_report(y_test, pred_rf, target_names=["Stayed", "Churned"], digits=3))

gb = Pipeline([
    ("prep", preprocessor),
    ("model", GradientBoostingClassifier(n_estimators=200, learning_rate=0.05,
                                         max_depth=3, subsample=0.9,
                                         random_state=SEED)),
])
gb.fit(X_train, y_train, model__sample_weight=sample_weight_train)

row_gb, proba_gb, pred_gb = evaluate("Gradient Boosting", gb, X_test, y_test)
print(classification_report(y_test, pred_gb, target_names=["Stayed", "Churned"], digits=3))

models = {"Logistic Regression": lr, "Random Forest": rf, "Gradient Boosting": gb}
probas = {"Logistic Regression": proba_lr, "Random Forest": proba_rf, "Gradient Boosting": proba_gb}
preds = {"Logistic Regression": pred_lr, "Random Forest": pred_rf, "Gradient Boosting": pred_gb}

metrics = pd.DataFrame([row_lr, row_rf, row_gb]).set_index("Model").round(4)
metrics.to_csv(RES / "metrics_comparison.csv")
metrics

# 5-fold cross-validation on the TRAINING set: a second opinion that does not touch the test set
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
cv_rows = []
for name, model in models.items():
    params = {"model__sample_weight": sample_weight_train} if name == "Gradient Boosting" else {}
    scores = cross_validate(model, X_train, y_train, cv=cv, params=params,
                            scoring=["roc_auc", "f1", "accuracy", "recall"], n_jobs=-1)
    cv_rows.append({"Model": name,
                    "CV_ROC_AUC": scores["test_roc_auc"].mean(),
                    "Std": scores["test_roc_auc"].std(),
                    "CV_F1": scores["test_f1"].mean(),
                    "CV_Accuracy": scores["test_accuracy"].mean(),
                    "CV_Recall": scores["test_recall"].mean()})

cv_results = pd.DataFrame(cv_rows).set_index("Model").round(4)
cv_results.to_csv(RES / "cv_results.csv")
cv_results

fig, ax = plt.subplots(figsize=(9.5, 4.2))
plot_cols = ["Accuracy", "Precision", "Recall", "F1", "ROC_AUC", "PR_AUC"]
metrics[plot_cols].T.plot(kind="bar", ax=ax, color=[COLORS[c] for c in metrics.index], width=0.78)
ax.set_ylim(0.4, 1.0)
ax.set_ylabel("Score")
ax.set_title("Evaluation metrics by model (test set, threshold 0.5)")
ax.legend(title="", fontsize=9, ncol=3)
ax.tick_params(axis="x", rotation=0)
fig.savefig(FIG / "fig13_metrics_comparison.png", bbox_inches="tight", facecolor="white")
plt.show()

fig, ax = plt.subplots(figsize=(5.8, 4.6))
for name in models:
    fpr, tpr, _ = roc_curve(y_test, probas[name])
    ax.plot(fpr, tpr, lw=2, color=COLORS[name],
            label=f"{name} (AUC = {metrics.loc[name, 'ROC_AUC']:.3f})")
ax.plot([0, 1], [0, 1], "k--", lw=1, alpha=0.6, label="Random guess (0.500)")
ax.set_xlabel("False positive rate")
ax.set_ylabel("True positive rate")
ax.set_title("ROC curves on the test set")
ax.legend(loc="lower right", fontsize=8.5)
fig.savefig(FIG / "fig10_roc_curves.png", bbox_inches="tight", facecolor="white")
plt.show()

fig, ax = plt.subplots(figsize=(5.8, 4.6))
baseline = y_test.mean()
for name in models:
    prec, rec, _ = precision_recall_curve(y_test, probas[name])
    ax.plot(rec, prec, lw=2, color=COLORS[name],
            label=f"{name} (PR-AUC = {metrics.loc[name, 'PR_AUC']:.3f})")
ax.axhline(baseline, ls="--", color="k", lw=1, alpha=0.6,
           label=f"No-skill baseline ({baseline:.3f})")
ax.set_xlabel("Recall")
ax.set_ylabel("Precision")
ax.set_title("Precision-recall curves")
ax.legend(loc="upper right", fontsize=8.5)
fig.savefig(FIG / "fig11_pr_curves.png", bbox_inches="tight", facecolor="white")
plt.show()

fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.4))
for ax, name in zip(axes, models):
    cm = confusion_matrix(y_test, preds[name])
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax,
                xticklabels=["Predicted stay", "Predicted churn"],
                yticklabels=["Actually stayed", "Actually churned"])
    ax.set_title(name, fontsize=11)
fig.savefig(FIG / "fig12_confusion_matrices.png", bbox_inches="tight", facecolor="white")
plt.show()

for name in models:
    tn, fp, fn, tp = confusion_matrix(y_test, preds[name]).ravel()
    print(f"{name:20s} caught {tp:3d} of {tp+fn} churners, "
          f"missed {fn:3d}, false alarms {fp:3d}, correctly left alone {tn:4d}")

threshold_rows = []
for th in [0.20, 0.30, 0.40, 0.50, 0.60, 0.70]:
    pred = (proba_gb >= th).astype(int)
    threshold_rows.append({"threshold": th,
                           "precision": round(precision_score(y_test, pred), 4),
                           "recall": round(recall_score(y_test, pred), 4),
                           "f1": round(f1_score(y_test, pred), 4),
                           "customers_flagged": int(pred.sum())})
pd.DataFrame(threshold_rows)

fig, ax = plt.subplots(figsize=(6.4, 4))
ths = np.arange(0.10, 0.91, 0.05)
ax.plot(ths, [precision_score(y_test, (proba_gb >= t).astype(int), zero_division=0) for t in ths],
        marker="o", label="Precision", color="#2E86C1")
ax.plot(ths, [recall_score(y_test, (proba_gb >= t).astype(int)) for t in ths],
        marker="s", label="Recall", color="#C0392B")
ax.plot(ths, [f1_score(y_test, (proba_gb >= t).astype(int)) for t in ths],
        marker="^", label="F1", color="#27AE60")
ax.axvline(0.5, ls="--", color="k", lw=1, alpha=0.6)
ax.set_xlabel("Decision threshold")
ax.set_ylabel("Score")
ax.set_title("Precision and recall trade-off (Gradient Boosting)")
ax.legend()
fig.savefig(FIG / "fig16_threshold.png", bbox_inches="tight", facecolor="white")
plt.show()

perm = permutation_importance(gb, X_test, y_test, scoring="roc_auc",
                              n_repeats=10, random_state=SEED, n_jobs=-1)
importance = (pd.DataFrame({"feature": X_test.columns,
                            "importance": perm.importances_mean,
                            "std": perm.importances_std})
              .sort_values("importance", ascending=False).round(4))
importance.to_csv(RES / "feature_importance.csv", index=False)
importance.head(12)

top = importance.head(15).sort_values("importance")
fig, ax = plt.subplots(figsize=(7, 5))
ax.barh(top["feature"], top["importance"], xerr=top["std"], color="#8E44AD", height=0.65)
ax.set_xlabel("Drop in ROC-AUC when the feature is shuffled")
ax.set_title("Top drivers of churn (Gradient Boosting)")
fig.savefig(FIG / "fig14_feature_importance.png", bbox_inches="tight", facecolor="white")
plt.show()

rf_names = [f.split("__")[1] for f in rf.named_steps["prep"].get_feature_names_out()]
rf_imp = (pd.DataFrame({"feature": rf_names,
                        "importance": rf.named_steps["model"].feature_importances_})
          .sort_values("importance", ascending=False).round(4).head(10))
rf_imp.reset_index(drop=True)

scored = pd.DataFrame({"actual": y_test.values, "proba": proba_gb})
scored = scored.sort_values("proba", ascending=False).reset_index(drop=True)
scored["decile"] = pd.qcut(scored.index, 10, labels=range(1, 11))

lift = scored.groupby("decile", observed=True).agg(customers=("actual", "size"),
                                                   churners=("actual", "sum"))
lift["churn_rate_%"] = (lift.churners / lift.customers * 100).round(2)
lift["cumulative_churners"] = lift.churners.cumsum()
lift["cumulative_%_captured"] = (lift.cumulative_churners / lift.churners.sum() * 100).round(2)
lift.to_csv(RES / "decile_lift.csv")
lift

fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(lift.index.astype(int), lift["churn_rate_%"], color=C_CHURN, width=0.65)
ax.axhline(y_test.mean() * 100, ls="--", color="k", lw=1.2,
           label=f"Overall test churn rate ({y_test.mean()*100:.1f}%)")
for x, v in zip(lift.index.astype(int), lift["churn_rate_%"]):
    ax.text(x, v + 1, f"{v:.0f}%", ha="center", fontsize=8.5)
ax.set_xlabel("Risk decile (1 = highest predicted risk)")
ax.set_ylabel("Actual churn rate (%)")
ax.set_title("The model concentrates churn in the top deciles")
ax.legend()
fig.savefig(FIG / "fig15_decile_lift.png", bbox_inches="tight", facecolor="white")
plt.show()

call_list = X_test.copy()
call_list["customerID"] = df.loc[X_test.index, "customerID"]
call_list["churn_probability"] = proba_gb.round(4)
call_list["actual_churn"] = y_test.values
call_list["monthly_charges"] = df.loc[X_test.index, "MonthlyCharges"].values
call_list["revenue_at_stake"] = (call_list["churn_probability"] * call_list["monthly_charges"]).round(2)

top50 = (call_list.sort_values("churn_probability", ascending=False)
         .head(50)[["customerID", "churn_probability", "Contract", "InternetService",
                    "PaymentMethod", "tenure", "monthly_charges", "revenue_at_stake",
                    "actual_churn"]])
top50.to_csv(RES / "top_50_at_risk.csv", index=False)
top50.head(10)

summary = pd.DataFrame([{
    "model": name,
    "accuracy": metrics.loc[name, "Accuracy"],
    "precision": metrics.loc[name, "Precision"],
    "recall": metrics.loc[name, "Recall"],
    "f1": metrics.loc[name, "F1"],
    "roc_auc": metrics.loc[name, "ROC_AUC"],
    "pr_auc": metrics.loc[name, "PR_AUC"],
    "cv_roc_auc": cv_results.loc[name, "CV_ROC_AUC"],
} for name in models])
summary.to_csv(RES / "model_summary.csv", index=False)

print("Saved to results/:")
for f in sorted(RES.glob("*.csv")):
    print("  -", f.name)