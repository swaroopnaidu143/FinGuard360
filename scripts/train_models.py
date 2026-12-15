
from pathlib import Path
from datetime import datetime, timezone

import json
import time
import os
import joblib
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    roc_curve
)


BASE = Path(__file__).resolve().parents[1]

SPLITS = BASE / "data/processed/splits"
MODELS = BASE / "artifacts/models"
REPORTS = BASE / "reports/ml"

MODELS.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

SEED = 42
N_JOBS = min(4, os.cpu_count() or 1)

TARGET = "is_fraud"

NUMERIC = [
    "amount",
    "log_amount",
    "sender_old_balance",
    "receiver_old_balance",
    "amount_balance_ratio",
    "sender_zero_balance",
    "receiver_zero_balance",
    "exceeds_sender_balance",
    "hour_of_day",
    "is_night_transaction",
    "is_merchant_receiver"
]

CATEGORICAL = ["transaction_type"]

FEATURES = NUMERIC + CATEGORICAL


def save_json(data, filename):

    with (REPORTS / filename).open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(data, file, indent=4)


def evaluate(y_true, probabilities, threshold=0.5):

    predictions = (
        probabilities >= threshold
    ).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1]
    ).ravel()

    return {
        "accuracy": float(
            accuracy_score(y_true, predictions)
        ),
        "precision": float(
            precision_score(
                y_true, predictions, zero_division=0
            )
        ),
        "recall": float(
            recall_score(
                y_true, predictions, zero_division=0
            )
        ),
        "f1_score": float(
            f1_score(
                y_true, predictions, zero_division=0
            )
        ),
        "roc_auc": float(
            roc_auc_score(y_true, probabilities)
        ),
        "average_precision": float(
            average_precision_score(
                y_true, probabilities
            )
        ),
        "false_positive_rate": float(
            fp / max(fp + tn, 1)
        ),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
        "threshold": float(threshold)
    }


def create_preprocessor():

    return ColumnTransformer([
        (
            "numeric",
            StandardScaler(),
            NUMERIC
        ),
        (
            "categorical",
            OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=False
            ),
            CATEGORICAL
        )
    ])


def save_chart(filename):

    plt.tight_layout()

    plt.savefig(
        REPORTS / filename,
        dpi=180,
        bbox_inches="tight"
    )

    plt.close()


def main():

    print("=" * 70)
    print("FINGUARD 360 - ML TRAINING PIPELINE")
    print("=" * 70)

    verification_path = (
        BASE / "reports/pipeline_verification_report.json"
    )

    with verification_path.open(
        encoding="utf-8"
    ) as file:

        verification = json.load(file)

    if (
        verification.get("status") != "PASSED"
        or verification.get("failed_checks") != 0
    ):
        raise RuntimeError(
            "Data engineering verification must pass first"
        )

    print("\n[1] Loading chronological datasets")

    train = pd.read_parquet(
        SPLITS / "train.parquet",
        columns=FEATURES + [TARGET]
    )

    validation = pd.read_parquet(
        SPLITS / "validation.parquet",
        columns=FEATURES + [TARGET]
    )

    original_train_size = len(train)

    print(f"Training records: {len(train):,}")
    print(f"Validation records: {len(validation):,}")

    print("\n[2] Preparing resource-efficient training sample")

    positive = train[train[TARGET] == 1]

    negative = train[train[TARGET] == 0]

    negative = negative.sample(
        n=min(300000, len(negative)),
        random_state=SEED
    )

    train = pd.concat([
        positive,
        negative
    ]).sample(
        frac=1,
        random_state=SEED
    ).reset_index(drop=True)

    del positive, negative

    X_train = train[FEATURES]
    y_train = train[TARGET]

    X_val = validation[FEATURES]
    y_val = validation[TARGET]

    class_ratio = (
        (y_train == 0).sum()
        / (y_train == 1).sum()
    )

    print(f"Sampled training records: {len(train):,}")
    print(f"Training fraud records: {y_train.sum():,}")
    print(f"Class weight ratio: {class_ratio:.4f}")

    print("\n[3] Initializing models")

    candidates = {
        "logistic_regression": LogisticRegression(
            max_iter=500,
            class_weight="balanced",
            random_state=SEED
        ),

        "random_forest": RandomForestClassifier(
            n_estimators=80,
            max_depth=16,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            random_state=SEED,
            n_jobs=N_JOBS
        ),

        "xgboost": XGBClassifier(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.9,
            scale_pos_weight=float(class_ratio),
            eval_metric="aucpr",
            tree_method="hist",
            random_state=SEED,
            n_jobs=N_JOBS
        )
    }

    results = {}

    best_model = None
    best_name = None
    best_score = -1

    print("\n[4] Training and validating models")

    for name, estimator in candidates.items():

        print(f"\n[TRAINING] {name}", flush=True)

        start = time.perf_counter()

        pipeline = Pipeline([
            ("preprocessor", create_preprocessor()),
            ("classifier", estimator)
        ])

        pipeline.fit(X_train, y_train)

        probabilities = pipeline.predict_proba(
            X_val
        )[:, 1]

        metrics = evaluate(
            y_val,
            probabilities
        )

        metrics["training_seconds"] = round(
            time.perf_counter() - start,
            2
        )

        results[name] = metrics

        joblib.dump(
            pipeline,
            MODELS / f"{name}.joblib",
            compress=3
        )

        print(
            f"Average precision: "
            f"{metrics['average_precision']:.4f}"
        )

        print(
            f"Recall: {metrics['recall']:.4f}"
        )

        print(
            f"F1 score: {metrics['f1_score']:.4f}"
        )

        print(
            f"Time: {metrics['training_seconds']} seconds"
        )

        if metrics["average_precision"] > best_score:

            best_score = metrics["average_precision"]
            best_name = name
            best_model = pipeline

    print(f"\n[BEST MODEL] {best_name}")

    save_json(results, "model_comparison.json")

    comparison = pd.DataFrame(results).T

    comparison.to_csv(
        REPORTS / "model_comparison.csv"
    )

    comparison[
        ["average_precision", "recall", "f1_score"]
    ].plot(
        kind="bar",
        figsize=(10, 6)
    )

    plt.title("Fraud Detection Model Comparison")
    plt.ylabel("Validation Score")
    plt.xticks(rotation=15)

    save_chart("01_model_comparison.png")

    print("\n[5] Optimizing decision threshold")

    val_probabilities = best_model.predict_proba(
        X_val
    )[:, 1]

    precision, recall, thresholds = (
        precision_recall_curve(
            y_val,
            val_probabilities
        )
    )

    f1_values = (
        2 * precision[:-1] * recall[:-1]
        / np.maximum(
            precision[:-1] + recall[:-1],
            1e-12
        )
    )

    best_index = int(np.argmax(f1_values))

    threshold = float(thresholds[best_index])

    print(f"Optimized threshold: {threshold:.6f}")

    validation_metrics = evaluate(
        y_val,
        val_probabilities,
        threshold
    )

    save_json(
        validation_metrics,
        "optimized_validation_metrics.json"
    )

    print("\n[6] Evaluating held-out test dataset")

    test = pd.read_parquet(
        SPLITS / "test.parquet",
        columns=FEATURES + [TARGET]
    )

    X_test = test[FEATURES]
    y_test = test[TARGET]

    test_probabilities = best_model.predict_proba(
        X_test
    )[:, 1]

    test_metrics = evaluate(
        y_test,
        test_probabilities,
        threshold
    )

    save_json(
        test_metrics,
        "final_test_metrics.json"
    )

    print("\nFINAL TEST METRICS")

    for key, value in test_metrics.items():

        print(f"{key}: {value}")

    print("\n[7] Generating evaluation charts")

    matrix = np.array([
        [
            test_metrics["true_negatives"],
            test_metrics["false_positives"]
        ],
        [
            test_metrics["false_negatives"],
            test_metrics["true_positives"]
        ]
    ])

    import seaborn as sns

    plt.figure(figsize=(7, 5))

    sns.heatmap(
        matrix,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=["Legitimate", "Fraud"],
        yticklabels=["Legitimate", "Fraud"]
    )

    plt.title("Fraud Detection Confusion Matrix")
    plt.xlabel("Predicted Class")
    plt.ylabel("Actual Class")

    save_chart("02_confusion_matrix.png")

    fpr, tpr, _ = roc_curve(
        y_test,
        test_probabilities
    )

    plt.figure(figsize=(8, 5))

    plt.plot(
        fpr,
        tpr,
        label=f"AUC = {test_metrics['roc_auc']:.4f}"
    )

    plt.plot([0, 1], [0, 1], "--")

    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title("ROC Curve")
    plt.legend()

    save_chart("03_roc_curve.png")

    p, r, _ = precision_recall_curve(
        y_test,
        test_probabilities
    )

    plt.figure(figsize=(8, 5))

    plt.plot(
        r,
        p,
        label=(
            f"AP = "
            f"{test_metrics['average_precision']:.4f}"
        )
    )

    plt.axhline(
        float(y_test.mean()),
        linestyle="--",
        label="No-skill baseline"
    )

    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title("Precision-Recall Curve")
    plt.legend()

    save_chart("04_precision_recall_curve.png")

    print("\n[8] Saving selected model")

    artifact = {
        "model": best_model,
        "model_name": best_name,
        "model_version": "1.0.0",
        "threshold": threshold,
        "features": FEATURES,
        "dataset": "PaySim",
        "synthetic_data": True
    }

    joblib.dump(
        artifact,
        MODELS / "fraud_detector.joblib",
        compress=3
    )

    metadata = {
        "project": "FinGuard 360",
        "model_name": best_name,
        "model_version": "1.0.0",
        "threshold": threshold,
        "features": FEATURES,
        "dataset": "PaySim",
        "synthetic_data": True,
        "original_training_records": original_train_size,
        "sampled_training_records": len(train),
        "validation_records": len(validation),
        "test_records": len(test),
        "training_strategy": (
            "All training fraud records plus sampled "
            "legitimate training records"
        ),
        "selection_metric": "average_precision",
        "threshold_metric": "validation_f1",
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "test_metrics": test_metrics
    }

    save_json(metadata, "model_metadata.json")

    print("\n[9] Generating SHAP explanations")

    try:

        import shap

        preprocessor = best_model.named_steps[
            "preprocessor"
        ]

        classifier = best_model.named_steps[
            "classifier"
        ]

        background = preprocessor.transform(
            X_train.sample(
                n=min(100, len(X_train)),
                random_state=SEED
            )
        )

        explanation_sample = preprocessor.transform(
            X_val.sample(
                n=min(100, len(X_val)),
                random_state=SEED
            )
        )

        names = preprocessor.get_feature_names_out()

        explainer = shap.Explainer(
            lambda values: classifier.predict_proba(
                values
            )[:, 1],
            background,
            algorithm="permutation",
            feature_names=list(names),
            seed=SEED
        )

        explanations = explainer(
            explanation_sample,
            max_evals=2 * len(names) + 1
        )

        shap.plots.bar(
            explanations,
            max_display=15,
            show=False
        )

        save_chart("05_shap_feature_importance.png")

        save_json(
            {"status": "PASSED"},
            "explainability_status.json"
        )

        print("[PASS] SHAP explanation generated")

    except Exception as error:

        save_json(
            {
                "status": "FAILED",
                "error": str(error)
            },
            "explainability_status.json"
        )

        print(f"[WARNING] SHAP failed: {error}")

    print("\n" + "=" * 70)
    print("ML TRAINING AND EVALUATION COMPLETED")
    print(f"Selected model: {best_name}")
    print(f"Decision threshold: {threshold:.6f}")
    print(f"Artifacts: {MODELS}")
    print(f"Reports: {REPORTS}")
    print("=" * 70)


if __name__ == "__main__":
    main()
