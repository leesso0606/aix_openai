# 프로그램 하지 말것. chat gpt로만 하시오.
# 냉장고에 있는 재료 2개이상 입력하세요.input입력 - 2개이상 입력하셔야 합니다.
# open ai api 프로그램을 구현하시오.


import os
from dotenv import load_dotenv
from openai import OpenAI
import openai

# 1. .env 파일에서 API 키 가져오기
load_dotenv()
api_key = os.getenv("open_ai_key")

# 2. OpenAI 클라이언트 생성
client = OpenAI(api_key=api_key)

# 3. 냉장고 재료 입력
while True:
    message = input("냉장고에 있는 재료를 2개 이상 입력하세요(쉼표로 구분): ")

    ingredients = [i.strip() for i in message.split(",") if i.strip()]

    if len(ingredients) >= 2:
        break

    print("재료를 2개 이상 입력하셔야 합니다.")

# 4. OpenAI API 요청
try:
    response = client.responses.create(
        model="gpt-4.1-mini",
        instructions="""
        당신은 요리 전문가입니다.
        사용자가 입력한 냉장고 재료를 활용하여 요리를 추천해주세요.

        1. 추천 요리명
        2. 필요한 재료
        3. 조리 방법
        4. 예상 조리 시간

        추가로 필요한 재료가 있다면 별도로 표시해주세요.
        """,
        input=message,
        max_output_tokens=1000
    )

    # 5. 결과 출력
    print("\n[추천 요리]")
    print(response.output_text)

except openai.APIError as error:
    print("error:", error)