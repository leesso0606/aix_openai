# import module
# module.add()
# module.minus()

# from module import add,minus
# from module import *            #module파일에 있는 모든걸 가져와라
# add()
# minus

# ----------------------------------------------------------------------


# 냉장고 안에 들어있는 재료를 입력해서
# 해당되는 요리를 추천받는 프로그램 구현

import os
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
import time

# 1. .env 가져오기
load_dotenv()
api_key=os.getenv('open_ai_key')


# 2. input입력 - 2개이상 입력하시오 : split()를 사용
# 2개 이상 아니면 다시 입력
while True:
    message = input("냉장고 속 재료를 쉼표로 구분해서 입력하세요.>>").strip()
    m_arr = message.split(',')
    if(len(m_arr))<2 :
        print("2개 이상을 입력하셔야 합니다. 구분은 쉼표로 하세요!")
    else:break
print('입력재료 개수:', len(m_arr))

# 3.client생성
client = OpenAI(api_key=api_key)

# 시작시간 체크
started_at = time.perf_counter()  #현재시간 저장: 처음시작시간

# 4. 모델생성
try:
    response = client.responses.create(
        model= "gpt-5.6",
        instructions=''' 당신은 요리 전문자, 셰프입니다.
        [요리이름],[4단계 요리법],[대체 가능한 재료] 로 구분해서 요리를 제안해주세요.
        ''',
        input=f"사용가능한 재료:{message}",
        max_output_tokens=600
    )
except Exception as e:
    print("에러코드: ",e)

result = response.output_text.strip()
finished_at = time.perf_counter()  #현재시간 저장 : 종료시간

# 5. 검색출력
print("[답변]")
print(result)
print("-"*50)
print(f"전체소요시간: {started_at - finished_at:.2f}초")
