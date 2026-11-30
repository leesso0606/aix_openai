import os
from dotenv import load_dotenv
from openai import OpenAI
import openai

#1. .env 파일 가져오기
load_dotenv()
# 키를 가져옴
api_key = os.getenv('open_ai_key')

#2.  open ai 클라이언트 생성 : api연결을 시켜줌.
client = OpenAI(api_key=api_key)

#3. openai에 보낼 검색어 입력
message = input("오늘의 주식시세에서 알고 싶은 종목 입력: ")

print("입력 검색 :", message)

# 4. 모델요청
try:
    response = client.responses.create(
        # model : 어떤 모델을 사용하냐, instructions : 문서정의/ 설명내용, 
        # input : 검색내용
        # max_output_tokens =1000
        model='gpt-5.6',
        instructions= "당신은 주식전문가 입니다. 해당 주식 종목에 대해 분석해주세요. [오늘예측],[앞으로의 전망]",
        input = message,
        max_output_tokens =600
    )
except openai.APIError as error:
    print('error:',error)
except Exception as e:
    print('error:',e)  


#5. 검색출력
result = response.output_text.strip()
print("검색결과:",result)
print(f"응답 식별자 :{response.id}")
print("구성보기: ",response)

