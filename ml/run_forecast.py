"""PubPark 주차장 혼잡도 시계열 예측 실행 스크립트.

    python run_forecast.py
"""
import warnings

import pandas as pd

from config import CSV_PATH, COL_TIME, FREQ, HORIZON, TASK, STEPS_PER_DAY
from data import make_synthetic, load_and_regularize
from features import build_features
from model import cross_validate, fit_with_early_stopping, predict, evaluate

warnings.filterwarnings("ignore")


def main():
    raw = pd.read_csv(CSV_PATH) if CSV_PATH else make_synthetic()
    data = build_features(load_and_regularize(raw))
    feature_cols = [c for c in data.columns if c not in (COL_TIME, "y")]
    print(f"rows={len(data):,}  features={len(feature_cols)}  task={TASK}  horizon={HORIZON}x{FREQ}")

    # 시간 순서 분할: 마지막 20% 를 테스트로 (셔플 금지) + 경계 gap
    cut = int(len(data) * 0.8)
    train, test = data.iloc[:cut], data.iloc[cut:]
    train = train[train[COL_TIME] < test[COL_TIME].min() - pd.Timedelta(FREQ) * HORIZON]

    print("\n[TimeSeriesSplit CV]")
    cross_validate(train, feature_cols)

    split = int(len(train) * 0.9)
    a, b = train.iloc[:split], train.iloc[split:]
    model = fit_with_early_stopping(a[feature_cols], a["y"], b[feature_cols], b["y"])

    print("\n[Test]")
    if TASK == "regression":   # 단순 베이스라인과 비교해야 모델 가치를 판단 가능
        evaluate(test["y"], test["occ_now"], "baseline(persistence)")
        evaluate(test["y"], test[f"lag_{STEPS_PER_DAY}"].fillna(test["occ_now"]),
                 "baseline(yesterday)")
    evaluate(test["y"], predict(model, test[feature_cols]), "LightGBM")

    imp = pd.Series(model.feature_importances_, index=feature_cols).sort_values(ascending=False)
    print("\n[Top feature importance]\n", imp.head(10).to_string())


if __name__ == "__main__":
    main()
