"""PubPark 시계열 예측 - 설정값. 실제 데이터 컬럼명/주기에 맞게 여기만 수정."""
import pandas as pd

CSV_PATH = None            # 예: "parking_log.csv" ; None이면 합성 데이터로 시험 실행
COL_TIME, COL_LOT = "timestamp", "lot_id"
COL_TOTAL, COL_AVAIL = "total_spaces", "available_spaces"

FREQ = "10min"             # 수집 주기에 맞춰 리샘플링
HORIZON = 3                # 몇 스텝(=FREQ 단위) 뒤를 예측할지 (3 -> 30분 뒤)
TASK = "regression"        # "regression" | "classification"
THRESH = 0.9               # 혼잡 기준 점유율 (classification 용)

STEPS_PER_DAY = int(pd.Timedelta("1D") / pd.Timedelta(FREQ))
LAGS = [1, 2, 3, 6, STEPS_PER_DAY, STEPS_PER_DAY * 7]   # 직전 / 전일 / 전주 동시간
ROLL_WINDOWS = [6, 18, STEPS_PER_DAY]
