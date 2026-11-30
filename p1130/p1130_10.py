# 멀티턴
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

# 4. 첫 번째 질문
message = f"{year}년 {month}월 역사 스토리 최고 조회수 영상 10개 리스트를 알려줘."

# 5. 이전 응답 ID 초기화
previous_id = None

# 6. 멀티턴 대화 시작
while True:
    try:
        response = client.responses.create(
            model="gpt-5.1",
            tools=[{"type": "web_search"}],
            previous_response_id=previous_id,
            instructions="""
            당신은 유튜브 영상 데이터 분석 전문가입니다.

            [검색 조건]
            - 국내 유튜브 채널영상
            - 역사를 주요 주제로 다루는 영상
            - 한국사, 세계사 모두 포함
            - 조회수 내림차순 정렬
            - 최대 10개 영상
            - 쇼츠 영상 제외
            - 중복 영상 제외
            - 확인되지 않은 정보는 임의로 작성하지 말 것

            [목록 출력 항목]
            1. 순위
            2. 영상 제목
            3. 채널명
            4. 조회수
            5. 업로드 날짜
            6. 영상 URL

            이전 대화 내용을 참고하여 추가 질문에 답변해주세요.
            최신 정보가 필요하면 웹 검색을 사용해주세요.
            """,
            input=message,
            max_output_tokens=3000
        )

        # 7. 답변 출력
        print("\n[ChatGPT 답변]")
        print(response.output_text)

        # 8. 응답 ID 저장
        previous_id = response.id

        # 9. 추가 질문 입력
        message = input("\n추가 질문을 입력하세요(종료: exit): ")

        if message.strip().lower() == "exit":
            print("프로그램을 종료합니다.")
            break

    except openai.APIError as error:
        print("error:", error)
        break