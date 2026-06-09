import os
import pandas as pd
import numpy as np


def run_preprocessing():
    # 1. 파일 경로 설정 (현재 실행되는 폴더 기준)
    base_path = os.getcwd()
    print(f"현재 작업 디렉토리: {base_path}")

    file_itunes = os.path.join(base_path, 'itunes_music_dataset.csv')
    file_itunes_global = os.path.join(base_path, 'itunes_global_music_dataset.csv')
    file_spotify = os.path.join(base_path, 'spotify_global_music_dataset.csv')

    # 2. 데이터 불러오기
    print("\n원본 데이터셋들을 불러오는 중")
    if not (os.path.exists(file_itunes) and os.path.exists(file_itunes_global) and os.path.exists(file_spotify)):
        print("에러: 원본 CSV 파일 중 일부가 누락. 파일명을 확인.")
        return

    df_itunes = pd.read_csv(file_itunes)
    df_itunes_global = pd.read_csv(file_itunes_global)
    df_spotify = pd.read_csv(file_spotify)

    # 3. 컬럼명 수정 및 통일
    df_itunes = df_itunes.rename(columns={'rating': 'content_rating'})

    # 공통적으로 사용할 핵심 컬럼 정의
    common_columns = [
        'track_id', 'track_name', 'artist_name', 'collection_name',
        'genre', 'user_rating', 'release_date', 'preview_url', 'artwork_url'
    ]

    # 각 데이터셋에서 공통 컬럼만 안전하게 추출하는 함수 (경고 메시지 방지용 .copy() 추가)
    def filter_columns(target_df, columns):
        df_copy = target_df.copy()
        for col in columns:
            if col not in df_copy.columns:
                df_copy[col] = np.nan
        return df_copy[columns].copy()

    df_itunes_filtered = filter_columns(df_itunes, common_columns)
    df_itunes_global_filtered = filter_columns(df_itunes_global, common_columns)
    df_spotify_filtered = filter_columns(df_spotify, common_columns)

    # 데이터 출처 표시 (SettingWithCopyWarning 방지)
    df_itunes_filtered.loc[:, 'source'] = 'itunes'
    df_itunes_global_filtered.loc[:, 'source'] = 'itunes_global'
    df_spotify_filtered.loc[:, 'source'] = 'spotify'

    # 4. 데이터 병합
    print("데이터셋 3개를 하나로 병합하는 중")
    df_merged = pd.concat([df_itunes_filtered, df_itunes_global_filtered, df_spotify_filtered], ignore_index=True)

    # 5. 데이터 정제 (Cleaning)
    print("데이터 기본 정제 및 결측치 처리 중")

    # 중복된 곡 제거
    initial_rows = len(df_merged)
    df_merged = df_merged.drop_duplicates(subset=['track_id'])
    df_merged = df_merged.drop_duplicates(subset=['track_name', 'artist_name'], keep='first')
    print(f"중복 제거 완료: {initial_rows}개 행 -> {len(df_merged)}개 행")

    # 곡명이나 아티스트명이 없는 데이터 삭제
    df_merged = df_merged.dropna(subset=['track_name', 'artist_name'])

    # 평점(user_rating) 데이터 타입을 숫자로 강제 변환 후, 결측치는 전체 평균값으로 채우기
    df_merged['user_rating'] = pd.to_numeric(df_merged['user_rating'], errors='coerce')
    mean_rating = df_merged['user_rating'].mean()
    df_merged['user_rating'] = df_merged['user_rating'].fillna(mean_rating)

    # 장르(genre) 결측치 및 텍스트 정제
    df_merged['genre'] = df_merged['genre'].fillna('Unknown')
    df_merged['genre'] = df_merged['genre'].str.lower().str.strip()

    # 날짜 데이터 포맷 변경 (연도만 추출)
    df_merged['release_date'] = pd.to_datetime(df_merged['release_date'], errors='coerce')
    df_merged['release_year'] = df_merged['release_date'].dt.year
    df_merged['release_year'] = df_merged['release_year'].fillna(0).astype(int)

    # 웹 서비스를 위한 음원 미리듣기(preview_url)
    print("웹 플레이어 구동을 위한 불량 음원 링크 차단 2차 필터링 중")
    before_preview_count = len(df_merged)

    # preview_url 컬럼이 비어있거나, 빈 칸, 혹은 문자열 nan인 녀석들을 걸러냄.
    df_merged = df_merged.dropna(subset=['preview_url'])
    df_merged = df_merged[df_merged['preview_url'].astype(str).str.strip() != '']
    df_merged = df_merged[df_merged['preview_url'].astype(str).str.lower() != 'nan']

    # 걸러진 최종 데이터 인덱스 깔끔하게 재정렬
    df_merged = df_merged.reset_index(drop=True)
    print(f"   -> 음원 확보 완료: {before_preview_count}개 곡 -> {len(df_merged)}개 곡 (소리 안 나는 곡 제외)")

    # 6. 전처리 완료된 데이터 저장
    output_file = os.path.join(base_path, 'cleaned_music_dataset.csv')
    df_merged.to_csv(output_file, index=False, encoding='utf-8-sig')

    print("\n=== 전처리 완료 ===")
    print(f"최종 저장된 파일명: {output_file}")
    print(f"AI 추천 서비스가 사용할 최종 음악 개수: {len(df_merged)} 곡")

    # 상위 5개 데이터 미리보기 출력
    print("\n최종 데이터 샘플 확인")
    print(df_merged[['track_name', 'artist_name', 'genre', 'user_rating', 'release_year']].head())


if __name__ == "__main__":
    run_preprocessing()