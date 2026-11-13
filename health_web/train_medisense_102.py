"""Train and evaluate 102-disease research models; never modify the web app.
Run from anywhere: python -u train_medisense_102.py
Requires: pandas numpy scikit-learn joblib
"""
from pathlib import Path
import json
import time
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GroupShuffleSplit

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "medisense_secili_hastaliklar.csv"
OUT = ROOT / "models_102"
SEED = 42
MAX_MASKED_TEST = 5000


def group_split(X, y, groups):
    """Avoid leaking identical symptom vectors across train/test."""
    all_classes = set(y)
    splitter = GroupShuffleSplit(n_splits=30, test_size=0.20, random_state=SEED)
    best = None
    best_score = (-1, -1)
    for train_idx, test_idx in splitter.split(X, y, groups):
        train_classes, test_classes = set(y[train_idx]), set(y[test_idx])
        score = (len(train_classes & test_classes), len(test_classes))
        if score > best_score:
            best = train_idx, test_idx
            best_score = score
        if train_classes == all_classes and test_classes == all_classes:
            break
    if best is None or set(y[best[0]]) != all_classes:
        raise ValueError("Train split does not contain every disease class")
    return best


def keep_k_symptoms(X, k, rng):
    result = np.zeros_like(X, dtype=np.uint8)
    for i, row in enumerate(X):
        positives = np.flatnonzero(row)
        chosen = rng.choice(positives, size=k, replace=False)
        result[i, chosen] = 1
    return result


def evaluate(model, X, y, scenario):
    predicted = model.predict(X)
    return {
        "scenario": scenario,
        "samples": len(y),
        "accuracy": round(float(accuracy_score(y, predicted)), 4),
        "macro_f1": round(float(f1_score(y, predicted, average="macro", zero_division=0)), 4),
    }


def main():
    if not DATA.is_file():
        raise FileNotFoundError(f"CSV not found: {DATA}")
    if OUT.exists():
        raise FileExistsError(
            f"{OUT} already exists. Existing model outputs are protected; "
            "rename that directory before rerunning."
        )
    print(f"Reading: {DATA}", flush=True)
    df = pd.read_csv(DATA, low_memory=False)
    if "diseases" not in df:
        raise ValueError("CSV must contain a 'diseases' column")
    if df["diseases"].isna().any():
        raise ValueError("Missing disease labels")
    features = [name for name in df.columns if name != "diseases"]
    if len(features) != len(set(features)):
        raise ValueError("Duplicate feature names")
    Xdf = df[features].apply(pd.to_numeric, errors="raise")
    if Xdf.isna().any().any() or not Xdf.isin([0, 1]).all().all():
        raise ValueError("Symptom features must contain only 0 or 1")
    X = Xdf.to_numpy(dtype=np.uint8)
    y = df["diseases"].astype(str).str.strip().to_numpy()
    if (y == "").any():
        raise ValueError("Empty disease label")
    groups = pd.util.hash_pandas_object(Xdf, index=False).to_numpy()
    tr, te = group_split(X, y, groups)
    Xtr, Xte, ytr, yte = X[tr], X[te], y[tr], y[te]
    print(f"Rows: {len(X):,} | Diseases: {len(set(y))} | Features: {len(features)}", flush=True)
    print(f"Train: {len(tr):,} | Test: {len(te):,}", flush=True)
    print(f"Overlapping symptom vectors: {len(set(groups[tr]) & set(groups[te]))}", flush=True)

    rng = np.random.default_rng(SEED + 200)
    masked_tests = {}
    for k in (2, 3, 4):
        eligible = np.flatnonzero(Xte.sum(axis=1) >= k)
        selected = rng.choice(eligible, size=min(MAX_MASKED_TEST, len(eligible)), replace=False)
        masked_tests[k] = (keep_k_symptoms(Xte[selected], k, rng), yte[selected])
        print(f"Prepared {len(selected):,} shared test samples for {k} symptoms", flush=True)

    models = {
        "logistic_regression": LogisticRegression(max_iter=1200, solver="lbfgs"),
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=SEED, n_jobs=-1),
        "extra_trees": ExtraTreesClassifier(n_estimators=200, random_state=SEED, n_jobs=-1),
    }
    OUT.mkdir(parents=True, exist_ok=False)
    rows = []
    for name, model in models.items():
        print(f"\nTraining {name}...", flush=True)
        start = time.perf_counter()
        model.fit(Xtr, ytr)
        print(f"Trained in {time.perf_counter() - start:.1f}s", flush=True)
        result = evaluate(model, Xte, yte, "full_test")
        rows.append({"model": name, **result})
        print(f"Full test: accuracy={result['accuracy']:.4f}, macro_f1={result['macro_f1']:.4f}", flush=True)
        for k, (masked_X, masked_y) in masked_tests.items():
            result = evaluate(model, masked_X, masked_y, f"masked_{k}_symptoms")
            rows.append({"model": name, **result})
            print(f"{k} symptoms: accuracy={result['accuracy']:.4f}, macro_f1={result['macro_f1']:.4f}", flush=True)
        joblib.dump(model, OUT / f"{name}.joblib")

    pd.DataFrame(rows).to_csv(OUT / "comparison.csv", index=False)
    metadata = {
        "dataset": DATA.name,
        "dataset_rows": int(len(X)),
        "train_rows": int(len(tr)),
        "test_rows": int(len(te)),
        "disease_count": int(len(set(y))),
        "feature_names": features,
        "disease_names": sorted(set(y)),
        "random_seed": SEED,
        "grouped_by_identical_symptom_vectors": True,
        "evaluation_note": "Synthetic-dataset evaluation only; not clinical accuracy or validation.",
    }
    (OUT / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nRESULTS:", flush=True)
    print(pd.DataFrame(rows).to_string(index=False), flush=True)
    print(f"\nSaved only to: {OUT}", flush=True)
    print("Existing app, NHS content and 200-disease models unchanged.", flush=True)


if __name__ == "__main__":
    main()
