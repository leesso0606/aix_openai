# 실시간 긴급의료조치를 단계별로 대해서 설명해줘

import os
import time 
from dotenv import load_dotenv
from openai import OpenAI
import openai

load_dotenv()
api_key=os.getenv("open_ai_key")

#2. 정보입력
message = input("궁금한 점을 입력해주세요.>>").strip()

# client
client = OpenAI(api_key=api_key)
started_at = time.perf_counter()

# 실시간 스트리밍
first_delta_at = None
pieces =[]
completed_response = None

#4. model
try:
    response = client.responses.create(
        model = 'gpt-5.6-sol',
        instructions=''' 당신은 긴급의료 전문의 입니다.
        간략하게 설명해주세요.
        ''',
        input = message,
        max_output_tokens=1000,
        stream=True
    )

    for event in response:
        if event.type=='response.output_text.delta':
            if first_delta_at is None:
                first_delta_at = time.perf_counter()

            pieces.append(event.delta)
            print(event.delta, end='', flush=True)
        elif event.type=='response.completed':
            completed_response = event.response

except Exception as e:
    print(f'에러 : {e}')

finished_at = time.perf_counter()

print()

if completed_response is None:
    raise RuntimeError('response.completed 이벤트를 받지 못함.')

result = ''.join(pieces)

if not result.strip():
    raise RuntimeError("수집한 데이터가 없습니다.")

# 검색출력
print()
print(f'첫번째 출력된 시간 : {first_delta_at-started_at:.2f} 초')
print(f'전체 소요 시간 : {finished_at-started_at:.2f} 초')
print(f'수집한 전체 글자개수 : {len(result)} 개')
print(f'완료 이벤트 확인 : {completed_response.status == 'completed'}')