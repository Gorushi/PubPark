"""데이터 로드, 수집 주기 통일, 점유율 계산."""
import numpy as np
import pandas as pd

from config import COL_TIME, COL_LOT, COL_TOTAL, COL_AVAIL, FREQ


def make_synthetic(n_days=60, n_lots=5, seed=0):
    """CSV가 없을 때 코드 검증용 합성 데이터 (낮 시간 피크 + 주말 효과)."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-01-01", periods=n_days * 144, freq=FREQ)
    rows = []
    for lot in range(n_lots):
        total = int(rng.integers(80, 400))
        h = idx.hour + idx.minute / 60
        base = 0.35 + 0.45 * np.exp(-((h - 14) ** 2) / 18)
        base = base * np.where(idx.dayofweek >= 5, 0.7, 1.0) + lot * 0.02
        occ = np.clip(base + rng.normal(0, 0.05, len(idx)), 0, 1)
        rows.append(pd.DataFrame({
            COL_TIME: idx, COL_LOT: f"lot_{lot}", COL_TOTAL: total,
            COL_AVAIL: (total * (1 - occ)).round().astype(int)}))
    return pd.concat(rows, ignore_index=True)


def load_and_regularize(df):
    """주차장별 주기 통일 + 짧은 결측 보간 + 점유율(occ) 계산."""
    df = df.copy()
    df[COL_TIME] = pd.to_datetime(df[COL_TIME])
    out = []
    for lot, g in df.groupby(COL_LOT):
        g = (g.set_index(COL_TIME).sort_index()
               [[COL_TOTAL, COL_AVAIL]].resample(FREQ).mean())
        g[[COL_TOTAL, COL_AVAIL]] = g[[COL_TOTAL, COL_AVAIL]].interpolate(limit=6)
        g[COL_LOT] = lot
        out.append(g.reset_index())
    df = pd.concat(out, ignore_index=True).dropna()
    df["occ"] = (1 - df[COL_AVAIL] / df[COL_TOTAL]).clip(0, 1)
    return df.sort_values([COL_LOT, COL_TIME]).reset_index(drop=True)
