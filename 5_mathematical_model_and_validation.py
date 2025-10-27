import numpy as np
from sklearn.model_selection import StratifiedKFold
from scipy import stats
from scipy.stats import shapiro, normaltest, wilcoxon, t

"""
This script performs stratified k-fold cross-validation with multiple runs to evaluate the folliculogenesis mathematical model.
"""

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
    Perform stratified k-fold cross-validation multiple times, analyzing residuals for normality and bias.
    For each run:
    - Split data into k folds, maintaining group proportions.
    - Train on k-1 folds and test on the remaining fold.
    - Collect residuals and analyze their distribution.
    - Test for bias in residuals.
    :param A: ndarray. Design matrix
    :param y: ndarray. Observed values
    :param groups: ndarray. Group labels for stratification
    :param k:int. Number of folds
    :param n_runs: int. Number of repeated runs

    :return:
    all_params: ndarray. Collected parameters from all runs
    all_residuals: ndarray. Collected residuals from all runs
    """
    all_params = []
    all_residuals = []

    runs_with_normal_residuals = 0
    runs_with_no_bias = 0

    for run in range(n_runs):
        seed = 321 + run
        skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=seed)

        print(f"\n====== RUN {run+1} (seed={seed}) ======")
        residuals_in_run = []

        # K-Fold Cross-Validation loop
        for train_index, test_index in skf.split(A, groups):
            A_train, y_train = A[train_index], y[train_index]
            A_test, y_test = A[test_index], y[test_index]

        # Fit model on training data
            theta = solve(A_train, y_train)
            all_params.append(theta)

        # Predict and compute residuals on test data
            y_pred = A_test @ theta
            residuals = y_test - y_pred
            all_residuals.extend(residuals)
            residuals_in_run.extend(residuals)

        # --- Residual analysis per run ---
        residuals_in_run = np.array(residuals_in_run)
        shapiro_p = shapiro(residuals_in_run).pvalue
        dagostino_p = normaltest(residuals_in_run).pvalue

        print(f"  Shapiro p={shapiro_p:.4f}, D’Agostino p={dagostino_p:.4f}")

        # Normality check
        normal = False
        if shapiro_p > 0.05 and dagostino_p > 0.05:
            print("    Normal distribution")
            normal = True
            t_stat, p_val = stats.ttest_1samp(residuals_in_run, 0)
            test_name = "T-test"
            stat, p = t_stat, p_val
        else:
            print("    non-Normal distribution")
            try:
                w_stat, p_val = wilcoxon(residuals_in_run)
                test_name = "Wilcoxon"
                stat, p = w_stat, p_val
            except ValueError:
                test_name, stat, p = None, None, None

        # Bias check
        no_bias = False
        if test_name is not None:
            print(f"    → {test_name}: stat = {stat:.4f}, p = {p:.4f}")
            if p < 0.05:
                print("    Significant bias (mean ≠ 0)")
            else:
                print("    No bias (mean ≈ 0)")
                no_bias = True
        else:
            print("    No applicable test for aggregated residuals")

        # Update counters
        if normal:
            runs_with_normal_residuals += 1
        if no_bias:
            runs_with_no_bias += 1

    # Final summary of all runs
    print("\n==== Residuals summary ====")
    all_residuals = np.array(all_residuals)
    print(f"Runs with normally distributed aggregated residuals: {runs_with_normal_residuals} / {n_runs}")
    print(f"Runs with residual mean ≈ 0 (no bias): {runs_with_no_bias} / {n_runs}")

    return np.array(all_params), np.array(all_residuals)

# ==== DATA ====

# Design matrix (fill with your data in a 7-column matrix format)
A = np.array([
    [33, 28, 0, 0, 0, 0, 0],
    [13, 30, 0, 0, 11, 0, 0],
    [17, 17, 0, 0, 19, 0, 0],
    ...
    ])

# Observed values (fill with your data in a vector format)
y = np.array([24, 36, 13, ...])

# Label groups for stratification (e.g., 'T5', 'T6', 'T7')
groups = np.array(['T5'] * 20 + ['T6'] * 20 + ['T7'] * 20)

# ==== CROSS-VALIDATION ====
k = 5
n_runs = 10
all_parameters, all_residuals = kfold_stratified_cv_multiple_runs(A, y, groups, k=k, n_runs=n_runs)

# Compute mean, std, and 95% CI for parameters
final_mean = np.mean(all_parameters, axis=0)
final_std = np.std(all_parameters, axis=0, ddof=1)
stderr = final_std / np.sqrt(len(all_parameters))
t_val = t.ppf(0.975, df=len(all_parameters) - 1)
ci_lower = final_mean - t_val * stderr
ci_upper = final_mean + t_val * stderr

# ==== RESULTS ====
param_names = ['aT5', '1-aT4', 'aT6', 'aT7', 'bT5', 'bT6', 'bT7']
print("\n==== FINAL RESULTS ====")
print(f"{'Parameter':<10} {'Mean':>10} {'SD':>10} {'95% CI':^30}")
print("-"*66)
for name, mean, std, low, high in zip(param_names, final_mean, final_std, ci_lower, ci_upper):
    print(f"{name:<10} {mean:12.4f} {std:12.4f}   [{low:7.4f}, {high:7.4f}]")
