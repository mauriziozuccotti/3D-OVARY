"""
This script performs stratified k-fold cross-validation to compare A-P and D-V parameters.
"""

import numpy as np
from sklearn.model_selection import StratifiedKFold
from scipy.stats import shapiro, ttest_ind, mannwhitneyu, t
from statsmodels.stats.multitest import multipletests

def solve(A, y):
    """
        Solve the linear system Ax = y using least squares.

        A : ndarray
            Design matrix
        y : ndarray
            Observed values

        Returns
        -------
        x : ndarray
            Estimated parameters
    """
    x, resids, rank, s = np.linalg.lstsq(A, y, rcond=None)
    return x

def kfold_stratified_cv_multiple_runs(A, y, groups, k=5, n_runs=10):
    """
    Perform repeated stratified k-fold cross-validation.
    :param A: ndarray. Design matrix
    :param y: ndarray. Observed values
    :param groups: ndarray. Group labels for stratification
    :param k:int. Number of folds
    :param n_runs: int. Number of repeated runs

    :return:
    all_params : ndarray
        Collected parameters.
    """
    all_params = []

    for run in range(n_runs):
        seed = 321 + run
        skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=seed)
        # K-Fold Cross-Validation loop
        for train_index, test_index in skf.split(A, groups):
            A_train, y_train = A[train_index], y[train_index]

        # Fit model on training data
            theta = solve(A_train, y_train)
            all_params.append(theta)

    return np.array(all_params)

# ============ DATA ==============

# Design matrix (fill with your data in a 7-column matrix format)
A_AP = np.array([
    [33, 28, 0, 0, 0, 0, 0],
    [13, 30, 0, 0, 11, 0, 0],
    [17, 17, 0, 0, 19, 0, 0],
    ...
])

# Observed values (fill with your data in a vector format)
y_AP = np.array([
24, 36, 13, ...
])

A_DV = np.array([
    [31, 29, 0, 0, 0, 0, 0],
    [11, 11, 0, 0, 12, 0, 0],
    [13, 14, 0, 0, 16, 0, 0],
    ...
])

y_DV = np.array([23, 29, 10, ...])

# Label groups for stratification (e.g., 'T5', 'T6', 'T7')
groups = np.array(['T5']*10 + ['T6']*10 + ['T7']*10)

# ============ CROSS-VALIDATION ==============
k = 5
n_runs = 10

# Parameters estimation
params_AP = kfold_stratified_cv_multiple_runs(A_AP, y_AP, groups, k=k, n_runs=n_runs)
params_DV = kfold_stratified_cv_multiple_runs(A_DV, y_DV, groups, k=k, n_runs=n_runs)

# Compute Statistics
param_names = ['aT5','1-aT4','aT6','aT7','bT5','bT6','bT7']

def summary_stats(params):
    mean = np.mean(params, axis=0)
    std = np.std(params, axis=0, ddof=1)
    stderr = std / np.sqrt(len(params))
    t_val = t.ppf(0.975, df=len(params)-1)
    ci_lower = mean - t_val * stderr
    ci_upper = mean + t_val * stderr
    return mean, std, ci_lower, ci_upper

mean_AP, std_AP, ci_low_AP, ci_high_AP = summary_stats(params_AP)
mean_DV, std_DV, ci_low_DV, ci_high_DV = summary_stats(params_DV)

# ============== RESULTS ==============
print("\n==== AP parameters ====")
for name, m, s, l, h in zip(param_names, mean_AP, std_AP, ci_low_AP, ci_high_AP):
    print(f"{name:<10} {m:8.4f} ± {s:6.4f}  CI95% [{l:7.4f} - {h:7.4f}]")

print("\n==== DV parameters ====")
for name, m, s, l, h in zip(param_names, mean_DV, std_DV, ci_low_DV, ci_high_DV):
    print(f"{name:<10} {m:8.4f} ± {s:6.4f}  CI95% [{l:7.4f} - {h:7.4f}]")


# Statistical analysis  AP vs DV (independent samples) FDR correction
print("\n==== STATISTIC COMPARISON AP vs DV ====\n")

p_values = []
test_names = []
results_info = []

for i, name in enumerate(param_names):
    param_ap = params_AP[:, i]
    param_dv = params_DV[:, i]

    # Normality test
    _, p_shapiro_ap = shapiro(param_ap)
    _, p_shapiro_dv = shapiro(param_dv)
    normal = (p_shapiro_ap > 0.05) and (p_shapiro_dv > 0.05)
    normality_result = "Normal" if normal else "Non-normal"

    if normal:
        stat_test, p_test = ttest_ind(param_ap, param_dv)
        test_name = "independent t-test"
    else:
        stat_test, p_test = mannwhitneyu(param_ap, param_dv, alternative='two-sided')
        test_name = "Mann-Whitney U test"

    p_values.append(p_test)
    test_names.append(test_name)
    results_info.append((name, p_shapiro_ap, p_shapiro_dv, test_name, stat_test, p_test, normality_result))

# FDR correction
rejected, pvals_corrected, _, _ = multipletests(p_values, alpha=0.05, method='fdr_bh')

# ============== RESULTS ==============
for (name, p_shapiro_ap, p_shapiro_dv, test_name, stat_test, p_test, normality_result), p_corr, rej in zip(results_info, pvals_corrected, rejected):
    print(f"Parameter {name}:")
    print(f"  Normality AP: p={p_shapiro_ap:.4f}, DV: p={p_shapiro_dv:.4f} → {normality_result}")
    print(f"  Test : {test_name}, stat={stat_test:.4f}")
    print(f"  p-value  = {p_test:.4f}, adj p-value = {p_corr:.4f}")
    if rej:
        print("  significant difference")
    else:
        print("  not significant difference")
    print("-"*60)