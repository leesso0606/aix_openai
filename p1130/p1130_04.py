# 프로젝트 기획에 따른 단계별 추천을 해주는 프로그램을 구현하시오.
# 일기예보를 활용한 사업, 상권분석 프로젝트, 주식예측분석, 추천프로그램, 건강관리
# [데이터 분석 프로젝트 제목],[아이디어 기획의도],[아이디어 4p분석],[아이디어 실행방안]
import os
from dotenv import load_dotenv
from openai import OpenAI
import time

# 
load_dotenv()
api_key = os.getenv("open_ai_key")

# 2. 
message = input("프로젝트 기획에 따른 단계별 추천을 해주는 프로그램을 구현하시오.>>")

# 3.
client = OpenAI(api_key=api_key)

# 4.
try:
    response = client.responses.create(
        model="gpt-5.6",
        instructions=''' 당신은 데이터 분석기관의 기획자 입니다.
        [데이터 분석 프로젝트 제목],[아이디어 기획의도],[아이디어 4p분석],[아이디어 실행방안]''',
        input = message,
        max_output_tokens=600
    )
except Exception as e:
    print("error:",e)

result = response.output_text.strip()

# 5.
print('[ 답변 ]')
print(result)


