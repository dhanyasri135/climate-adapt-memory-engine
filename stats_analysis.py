from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
import statsmodels.api as sm

from dataset_builder import (
    CLIMATE_RISK_COLUMNS,
    DISASTER_COLUMNS,
    FINANCE_COLUMNS,
    INFRA_COLUMNS,
    PLAN_TYPE_COLUMNS,
    REGION_COLUMNS,
    STAKEHOLDER_COLUMNS,
)


def cramers_v(contingency_table: pd.DataFrame) -> float:
    chi2 = chi2_contingency(contingency_table)[0]
    n = contingency_table.to_numpy().sum()
    if n == 0:
        return 0.0
    phi2 = chi2 / n
    r, k = contingency_table.shape
    denom = max(min(k - 1, r - 1), 1)
    return float(np.sqrt(phi2 / denom))


def run_pairwise_chi_square(df: pd.DataFrame) -> pd.DataFrame:
    results: List[Dict] = []
    left_cols = CLIMATE_RISK_COLUMNS + DISASTER_COLUMNS
    right_cols = INFRA_COLUMNS + FINANCE_COLUMNS + STAKEHOLDER_COLUMNS

    for left in left_cols:
        for right in right_cols:
            if left not in df.columns or right not in df.columns:
                continue
            ct = pd.crosstab(df[left], df[right])
            if ct.shape[0] < 2 or ct.shape[1] < 2:
                continue
            chi2, p_value, dof, _ = chi2_contingency(ct)
            results.append(
                {
                    "feature_a": left,
                    "feature_b": right,
                    "chi2": float(chi2),
                    "p_value": float(p_value),
                    "dof": int(dof),
                    "cramers_v": cramers_v(ct),
                }
            )

    out = pd.DataFrame(results)
    if out.empty:
        return out
    return out.sort_values(["p_value", "cramers_v"], ascending=[True, False]).reset_index(drop=True)


def run_regression(df: pd.DataFrame) -> Dict:
    for col in PLAN_TYPE_COLUMNS + REGION_COLUMNS + INFRA_COLUMNS + FINANCE_COLUMNS + STAKEHOLDER_COLUMNS:
        if col not in df.columns:
            df[col] = 0

    # Proxy score for adaptation capacity at chunk level.
    df = df.copy()
    df["resilience_score"] = (
        df[INFRA_COLUMNS].sum(axis=1)
        + df[FINANCE_COLUMNS].sum(axis=1)
        + df[STAKEHOLDER_COLUMNS].sum(axis=1)
    )

    # Use reference coding to avoid dummy-variable trap.
    plan_predictors = PLAN_TYPE_COLUMNS[1:]
    region_predictors = REGION_COLUMNS[1:]
    risk_predictors = CLIMATE_RISK_COLUMNS[:-1]  # keep CR_Other as implicit baseline
    disaster_predictors = DISASTER_COLUMNS[:-1]  # keep ND_Other Hazards as implicit baseline

    predictors = plan_predictors + region_predictors + risk_predictors + disaster_predictors
    predictors = [c for c in predictors if c in df.columns]
    X = df[predictors].astype(float)
    X = sm.add_constant(X, has_constant="add")
    y = df["resilience_score"].astype(float)

    model = sm.OLS(y, X)
    fit = model.fit()

    coef_table = pd.DataFrame(
        {
            "term": fit.params.index,
            "coef": fit.params.values,
            "p_value": fit.pvalues.values,
        }
    ).sort_values("p_value")

    return {
        "r_squared": float(fit.rsquared),
        "adj_r_squared": float(fit.rsquared_adj),
        "n_obs": int(fit.nobs),
        "coefficients": coef_table.to_dict(orient="records"),
    }


def analyze_dataset(dataset_path: Path, top_n: int = 25) -> Dict:
    df = pd.read_csv(dataset_path)
    chi_df = run_pairwise_chi_square(df)
    reg = run_regression(df)

    return {
        "dataset_path": str(dataset_path),
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "top_chi_square": chi_df.head(top_n).to_dict(orient="records") if not chi_df.empty else [],
        "regression": reg,
    }
