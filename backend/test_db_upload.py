import requests
import math
import time
import json
import os
import threading
import api_key_priv as apikey

# 1. Firebase Admin SDK 라이브러리 임포트
import firebase_admin
from firebase_admin import credentials, firestore

CACHE_FILE = 'parking_cache.json'
cached_parking_data = {}

# 2. Firebase 초기화 (비공개 서비스 계정 키 파일 경로 지정 필요)
try:
    cred = credentials.Certificate('service-account.json') # 파일 경로에 맞게 수정해주세요
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    print("Firebase Admin SDK 초기화 성공")
except Exception as e:
    print(f"Firebase 초기화 실패: {e}")
    db = None

def load_cache_from_file():
    global cached_parking_data
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                cached_parking_data = json.load(f)
            print(f"로컬 파일에서 기존 캐시 로드 완료. 총 {len(cached_parking_data)}개")
        except Exception as e:
            print(f"로컬 캐시 파일 로드 실패: {e}")
    else:
        print("기존 로컬 캐시 파일 존재하지 않음")

def save_cache_to_file(data):
    try:
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print("최신 캐시 데이터 로컬 파일 백업 완료")
    except Exception as e:
        print(f"로컬 파일 백업 실패: {e}")

# 3. 개별 주차장 정보를 Firestore에 저장하는 함수
def save_to_firestore(pid, item):
    if not db:
        return
    try:
        doc_ref = db.collection("parking_lots").document(str(pid))
        
        # 실시간 데이터 업데이트 (merge=True로 기존 정적 정보 유지)
        doc_ref.set({
            "prk_center_name": item.get("prk_center_nm", "알 수 없음"),
            "total_capacity": int(item.get("prk_cmprt_co", 0)) if item.get("prk_cmprt_co") else 0,
            "current_available": int(item.get("prk_rt_co", 0)) if item.get("prk_rt_co") else 0,
            "last_updated": firestore.SERVER_TIMESTAMP
        }, merge=True)
        
        # 시간별 이력(history) 데이터 쌓기
        doc_ref.collection("history").add({
            "timestamp": firestore.SERVER_TIMESTAMP,
            "available_spaces": int(item.get("prk_rt_co", 0)) if item.get("prk_rt_co") else 0
        })
    except Exception as e:
        print(f"[Firestore 에러] 주차장 {pid} 저장 실패: {e}")

def update_parking_cache_loop():
    base_url = 'https://apis.data.go.kr/B553881/Parking/PrkRealtimeInfo'
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/json'
    }

    while True:
        print("\n[배치 시스템] 데이터 동기화 시작")
        
        init_url = f"{base_url}?serviceKey={apikey.api_key}&pageNo=1&numOfRows=1&format=2"
        try:
            res_init = requests.get(init_url, headers=headers, timeout=10)
            res_init.raise_for_status()
            total_count = int(res_init.json()['totalCount'])
        except Exception as e:
            print(f"초기화 실패, 3초 후 재시도: {e}")
            time.sleep(3)
            continue

        rows_per_page = 5000
        total_pages = math.ceil(total_count / rows_per_page)
        
        temp_cache = {}
        page = 1

        while page <= total_pages:
            page_url = f"{base_url}?serviceKey={apikey.api_key}&pageNo={page}&numOfRows={rows_per_page}&format=2"
            
            try:
                res = requests.get(page_url, headers=headers, timeout=15)
                res.raise_for_status()
                items = res.json().get('PrkRealtimeInfo', [])
                
                for item in items:
                    pid = item.get('prk_center_id')
                    if pid:
                        temp_cache[pid] = item
                
                print(f"[{page}/{total_pages}] 페이지 수집 완료")
                page += 1
                time.sleep(0.1)

            except Exception as e:
                print(f"[{page}페이지] 에러 발생 ({e}). 1초 후 해당 페이지 재시도")
                time.sleep(1)
        
        if temp_cache:
            global cached_parking_data
            
            # 4. 실시간 변동 비교 및 Firestore 저장 로직 실행
            print("[Firestore] 실시간 변경 감지 및 업로드 시작...")
            upload_count = 0
            for pid, item in temp_cache.items():
                old_item = cached_parking_data.get(pid)
                
                # 이전 수집값과 비교하여 잔여 주차대수(prk_rt_co)가 바뀌었을 때만 쓰기 실행
                current_val = item.get("prk_rt_co")
                old_val = old_item.get("prk_rt_co") if old_item else None
                
                if old_val is None or current_val != old_val:
                    save_to_firestore(pid, item)
                    upload_count += 1
            
            print(f"[Firestore] 변동 주차장 {upload_count}개 업로드 완료.")
            
            cached_parking_data = temp_cache
            print(f"동기화 완료. 총 {len(cached_parking_data)}개 캐시 로드 완료")
            save_cache_to_file(cached_parking_data)
        
        print("30초 후 다음 전체 갱신 시작")
        time.sleep(30)

def search_parking_from_cache(target_id):
    if not cached_parking_data:
        return {"error": "현재 캐시 데이터 비어 있음. 잠시 후 다시 시도 요망."}
    return cached_parking_data.get(target_id, {"error": "해당 ID의 주차장 정보 검색 실패."})

# 프로그램 시작 시 로컬 백업 파일 먼저 로드
load_cache_from_file()

bg_thread = threading.Thread(target=update_parking_cache_loop, daemon=True)
bg_thread.start()

while True:
    time.sleep(1)
