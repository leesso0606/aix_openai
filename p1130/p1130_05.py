import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI

load_dotenv()
api_key = os.getenv("open_ai_key")

# 2. input 입력
ingredients=input("해외여행지를 입력하세요.").strip()
started_at = time.perf_counter() # 현재시간저장 : 시작시간
# 실시간 스트리밍 하기 위한 변수로 사용
first_delta_at = None       # 첫글자가 얼마큼 시간이 걸렸는지 확인
pieces = []                 # pieces:list[str]=[]     #들어갈 타입 설명, 해도되고 안해도됨.
completed_response = None   #open ai result 완료 정보 확인 변수

# 3. client
client = OpenAI(api_key=api_key)

# 4. model
try:
    stream = client.responses.create(
        model='gpt-5.6',
        instructions=''' 당신은 10년이상 여행가이드을 내고 있는 여행작가입니다.(리얼 시리즈, 무작정 따라하기 등..)
        입력한 여행지에 해당되는 관광코스와 일정을 알려주세요.
        [여행지],[여행지코스],[여행지 설명],[일정]을 제안해주세요.''',
        input = f'여행목적지:{ingredients}',
        # max_output_tokens=600,
        stream= True    #스트리밍 형태로 전달함
    )

    # stream  리턴 값에 이벤트 필드 사용
    # response
    for event in stream:
        if event.type=='response.output_text.delta':
            if first_delta_at is None:                  #데이터 가져오는 시간을 체크하기 위해 추가
                first_delta_at = time.perf_counter()    #처음시간

            pieces.append(event.delta)                  #부분적인 정보를 리스트에 저장.
            print(event.delta,end='',flush=True)        #바로 출력
        elif event.type =='response.completed':
            completed_response = event.response         #완료 정보를 저장

except Exception as e:
    print("error", e)

finished_at = time.perf_counter()       #종료시간

print()
# 완료정보를 받지 못했을 때 에러처리
print("completed_response: ",completed_response)
if completed_response is None:
    raise RuntimeError('response.completed 이벤트를 받지 못함')

# 5. pieces에 list 저장된 정보를 1개의 text파일로출력
full_text = ''.join(pieces)

if not full_text.strip():
    raise RuntimeError("수집한 데이터가 없습니다.")

# 검색출력
print()
print(f'첫번째 출력된 시간: {first_delta_at - started_at:.2f}초')
print(f'전체소요시간: {finished_at-started_at:.2f}초')
print(f'수집한 전체 글자개수 : {len(full_text)}개')
print(f'완료 이벤트 확인 : {completed_response.status=='completed'}')
