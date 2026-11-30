# chat gpt유투브 : 이번달 역사스토리 최고 조회수영상 10개 리스트를 알려줘.
# chat gpt api 이용 파이썬 프로그램으로만들어줘


import os
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
import openai

# 1. API 키 가져오기
load_dotenv()
api_key = os.getenv("open_ai_key")

# 2. OpenAI 클라이언트 생성
client = OpenAI(api_key=api_key)

# 3. 현재 날짜 가져오기
today = datetime.now()
year = today.year
month = today.month

# 4. 검색 내용
message = f"{year}년 {month}월 역사 스토리 최고 조회수 영상 10개 리스트를 알려줘."

# 5. OpenAI API 요청
try:
    response = client.responses.create(
        model="gpt-4.1-mini",
        tools=[{"type": "web_search"}],
        tool_choice="required",
        instructions="""
        당신은 유튜브 영상 데이터 분석 전문가입니다.

        다음 조건에 맞는 영상을 검색해주세요.

        - 국내 유튜브 채널의 한국어 영상
        - 역사를 주요 주제로 다루는 영상
        - 한국사, 세계사 등 역사 분야 제한 없음
        - 이번 달에 업로드된 영상
        - 조회수 내림차순 정렬
        - 최대 10개 영상
        - 쇼츠 영상 제외
        - 중복 영상 제외
        - 확인되지 않은 정보는 임의로 작성하지 말 것

        [출력 항목]
        1. 순위
        2. 영상 제목
        3. 채널명
        4. 조회수
        5. 업로드 날짜
        6. 영상 URL
        """,
        input=message,
        max_output_tokens=3000
    )

    # 6. 결과 출력
    print(f"\n[{year}년 {month}월 역사 영상 조회수 TOP 10]")
    print(response.output_text)

except openai.APIError as error:
    print("error:", error)