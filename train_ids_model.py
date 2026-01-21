import random
import time
import joblib
from sklearn.ensemble import IsolationForest

MODEL_FILE = "ids_model.pkl"


def generate_normal_sample():
    avg_gap = random.uniform(0.02, 0.12)
    jitter = random.uniform(0.001, 0.02)
    rate = random.randint(6, 12)
    return [avg_gap, jitter, rate]


def main():
    print("[TRAIN] Generating baseline traffic samples...")

    dataset = []

    for _ in range(500):
        dataset.append(generate_normal_sample())

    print("[TRAIN] Training IsolationForest model...")

    model = IsolationForest(
        contamination=0.12,
        n_estimators=200,
        random_state=42
    )

    model.fit(dataset)

    joblib.dump(model, MODEL_FILE)

    print("[TRAIN] Model saved to:", MODEL_FILE)
    print("[TRAIN] Training complete")


if __name__ == "__main__":
    main()
