# Model Evaluation Report – AgriRent AI

## 1. Supervised Equipment Classification (`python -m app.ml.train_model`)
Evaluated on **259** held-out stratified test records (**21** classes, `random_state=42`):

| Algorithm | Accuracy | Weighted Precision | Weighted Recall | Weighted F1 |
| :--- | :--- | :--- | :--- | :--- |
| Decision Tree | 0.9846 | 0.9858 | 0.9846 | 0.9842 |
| Linear SVC | 0.9884 | 0.9899 | 0.9884 | 0.9880 |
| **Random Forest (Saved)** | **0.9961** | **0.9966** | **0.9961** | **0.9960** |

Full confusion matrix and per-run metadata are stored in `dataset/reports/classification_evaluation_report.json`.

## 2. Content-Based Recommendation (`python -m app.ml.evaluate_model`)
Evaluated on `SYNTHETIC_TEST_EQUIPMENT` (**7** test records, **4** synthetic queries) and compared against a lowest-price eligible baseline:

- `precision@3`: **1.0000** (Baseline: `1.0000`)
- `recall@3`: **1.0000** (Baseline: `1.0000`)
- `hit_rate@3`: **1.0000**
- `precision@5`: **1.0000** | `recall@5`: **1.0000** | `hit_rate@5`: **1.0000**
- `recommendation_coverage`: **0.8571**

## 3. Limitations
- Recommendation `Precision@K` and `Recall@K` are synthetic demonstration metrics only and do **not** represent real-world booking accuracy.
- Real farmer feedback telemetry (`recommendation_feedback`) is currently below the minimum threshold (`insufficient_real_labels`) for production accuracy claims.
