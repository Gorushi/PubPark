"""피처 엔지니어링: lag / rolling / 달력 피처와 타깃 생성."""
import numpy as np
import pandas as pd

from config import (COL_TIME, COL_LOT, COL_TOTAL, HORIZON, TASK, THRESH,
                    LAGS, ROLL_WINDOWS)


def build_features(df):
    """lot별로 shift 하여 주차장 간/미래 데이터 누수를 방지."""
    g = df.groupby(COL_LOT)["occ"]
    feats = {}
    for k in LAGS:
        feats[f"lag_{k}"] = g.shift(k)
    for w in ROLL_WINDOWS:
        feats[f"roll_mean_{w}"] = g.shift(1).rolling(w).mean().reset_index(level=0, drop=True)
        feats[f"roll_std_{w}"] = g.shift(1).rolling(w).std().reset_index(level=0, drop=True)
    feats["diff_1"] = g.diff(1)                       # 최근 증감 추세
    X = pd.DataFrame(feats, index=df.index)

    t = df[COL_TIME]
    X["hour"] = t.dt.hour + t.dt.minute / 60
    X["dow"] = t.dt.dayofweek
    X["is_weekend"] = (X["dow"] >= 5).astype(int)
    X["hour_sin"] = np.sin(2 * np.pi * X["hour"] / 24)
    X["hour_cos"] = np.cos(2 * np.pi * X["hour"] / 24)
    X["occ_now"] = df["occ"]
    X["total_spaces"] = df[COL_TOTAL]
    X[COL_LOT] = df[COL_LOT].astype("category")        # 주차장 ID 범주형

    y = g.shift(-HORIZON)                               # H 스텝 뒤 점유율
    if TASK == "classification":
        y = (y >= THRESH).astype(float).where(y.notna())
    data = pd.concat([df[[COL_TIME]], X, y.rename("y")], axis=1).dropna()
    return data.sort_values(COL_TIME).reset_index(drop=True)
