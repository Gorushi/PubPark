# ml - 주차장 혼잡도 시계열 예측

LightGBM 기반으로 H스텝 뒤 주차장 점유율(회귀) 또는 혼잡 여부(분류)를 예측합니다.

## 실행
```bash
pip install -r requirements.txt
python run_forecast.py        # config.py 의 CSV_PATH 가 None 이면 합성 데이터로 실행
```

## 구성
| 파일 | 역할 |
|---|---|
| config.py | 컬럼명, 수집 주기, 예측 horizon, 회귀/분류 선택 |
| data.py | 데이터 로드, 주기 통일, 점유율 계산 |
| features.py | lag / rolling / 달력 피처, 타깃 생성 |
| model.py | LightGBM 모델, 평가 지표, 시계열 교차검증 |
| run_forecast.py | 분할, 학습, 베이스라인 비교, 피처 중요도 |
