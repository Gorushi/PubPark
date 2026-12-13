"""LightGBM 모델 정의, 평가 지표, 시계열 교차검증."""
import lightgbm as lgb
from sklearn.metrics import (mean_absolute_error, mean_squared_error,
                             f1_score, roc_auc_score)
from sklearn.model_selection import TimeSeriesSplit

from config import TASK, HORIZON


def make_model():
    common = dict(n_estimators=2000, learning_rate=0.03, num_leaves=31,
                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
                  min_child_samples=30, reg_lambda=1.0, verbose=-1)
    if TASK == "regression":
        return lgb.LGBMRegressor(objective="regression_l1", **common)
    return lgb.LGBMClassifier(class_weight="balanced", **common)  # 혼잡=소수 클래스


def predict(model, X):
    return model.predict(X) if TASK == "regression" else model.predict_proba(X)[:, 1]


def evaluate(y_true, pred, name):
    if TASK == "regression":
        mae = mean_absolute_error(y_true, pred)
        rmse = mean_squared_error(y_true, pred) ** 0.5
        print(f"  {name:<22} MAE={mae:.4f}  RMSE={rmse:.4f}")
        return mae
    f1 = f1_score(y_true, pred > 0.5)
    auc = roc_auc_score(y_true, pred) if y_true.nunique() > 1 else float("nan")
    print(f"  {name:<22} F1={f1:.4f}  AUC={auc:.4f}")
    return f1


def fit_with_early_stopping(X_tr, y_tr, X_va, y_va):
    model = make_model()
    model.fit(X_tr, y_tr, eval_set=[(X_va, y_va)],
              callbacks=[lgb.early_stopping(100, verbose=False)])
    return model


def cross_validate(train, feature_cols, n_splits=4):
    """시간 순서를 지키는 CV. gap 으로 타깃 누수 경계를 차단."""
    tscv = TimeSeriesSplit(n_splits=n_splits, gap=HORIZON)
    for i, (tr, va) in enumerate(tscv.split(train)):
        a, b = train.iloc[tr], train.iloc[va]
        m = fit_with_early_stopping(a[feature_cols], a["y"], b[feature_cols], b["y"])
        evaluate(b["y"], predict(m, b[feature_cols]), f"fold {i + 1}")
