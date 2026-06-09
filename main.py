import os
import pandas as pd
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# FastAPI 앱 생성 및 정적 루트(CSS, JS) / HTML 템플릿 연결
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# 정제 완료된 데이터셋 불러오기
csv_path = "cleaned_music_dataset.csv"
raw_df = pd.read_csv(csv_path)

# 빈 음원 데이터 백엔드 로드 시점에서 최종 차단
df = raw_df.dropna(subset=['preview_url']).copy()
df = df[df['preview_url'].astype(str).str.strip() != '']
df = df[df['preview_url'].astype(str).str.lower() != 'nan']
df = df.reset_index(drop=True)

# 프론트엔드 통신 및 클릭 기반 취향 트래킹용 고유 ID 생성
df['song_id'] = df.index

# AI 연관도 연산을 위한 텍스트 수프(텍스트 합치기) 생성
df['soup'] = df['genre'].fillna('') + ' ' + df['artist_name'].fillna('') + ' ' + df['track_name'].fillna('')

# 텍스트 데이터를 AI가 이해할 수 있는 벡터 수치로 변환 (영어 불용어 제거)
tfidf = TfidfVectorizer(stop_words='english')
matrix = tfidf.fit_transform(df['soup'])

# 모든 곡들 간의 코사인 유사도 연산 매트릭스 완성
sim = cosine_similarity(matrix, matrix)


@app.get("/autocomplete")
async def search(q: str = ""):
    """ 유저가 검색창에 입력한 단어(q)를 기반으로 매칭되는 모든 곡을 찾는 API """
    if not q.strip():
        return JSONResponse([])  # 빈 검색어는 공백 리스트 반환

    word = q.lower().strip()  # 대소문자 구분을 없애기 위한 정규화

    # 제목이나 가수명에 검색어가 포함된 모든 행을 필터링
    matched = df[
        df['track_name'].astype(str).str.lower().str.contains(word) |
        df['artist_name'].astype(str).str.lower().str.contains(word)
        ]

    # 프론트엔드가 요구하는 간결한 데이터 포맷으로 경량화 구조 빌드
    res = []
    for _, row in matched.iterrows():
        res.append({
            "id": int(row['song_id']),
            "title": row['track_name'],
            "singer": row['artist_name']
        })
    return JSONResponse(res)  # 최종 실시간 스크롤 리스트용 JSON 데이터 응답


@app.get("/", response_class=HTMLResponse)
async def main(request: Request, id: int = None):
    """ 메인 웹 화면 렌더링 및 클릭한 곡 기반 AI 취향 플레이리스트 빌더 """
    ctx = {"request": request}  # HTML에 넘겨줄 데이터 저장소

    # 유저가 곡을 선택해서 유효한 ID 값이 파라미터로 넘어왔을 때 실행
    if id is not None and 0 <= id < len(df):

        # 1. 유저가 선택한 타겟 곡의 상세 정보 추출
        song = df.iloc[id].to_dict()

        # 2. 해당 곡의 코사인 유사도 벡터 배열을 꺼내와 높은 순으로 정렬
        scores = list(enumerate(sim[id]))
        scores = sorted(scores, key=lambda x: x[1], reverse=True)

        # 3. 나 자신을 제외하고 가장 닮은 연관 곡 상위 5곡 큐레이션 시작
        recs = []
        for idx, score in scores:
            if idx == id:
                continue  # 분석 기준이 되는 자기 자신은 연관 추천에서 제외

            row = df.iloc[idx]
            recs.append({
                "id": int(row["song_id"]),
                "title": row["track_name"],
                "singer": row["artist_name"],
                "genre": row["genre"],
                "rating": float(row["user_rating"]),
                "date": row.get("release_date", ""),
                "year": row.get("release_year", ""),
                "img": row.get("artwork_url", ""),
                "mp3": row["preview_url"]
            })

            # 딱 5개의 추천 카드가 채워지면 루프 스톱
            if len(recs) == 5:
                break

        # HTML 템플릿 엔진에 데이터 바인딩 주입
        ctx.update({"song": song, "recs": recs})

    return templates.TemplateResponse("index.html", ctx)