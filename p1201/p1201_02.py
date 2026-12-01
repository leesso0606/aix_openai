# 멀티턴
# 여행지를 입력하면 경주에 부모님과 여행, 부산에서 출발 1박2일 여행코스를 추천
# (경주라고 말하지 말고) 2박3일 여행코스로 변경해달라고 진행해보기

import os
import time
from dotenv import load_dotenv
import openai
from openai import OpenAI

# 
load_dotenv()
api_key=os.getenv("open_ai_key")

# client
client=OpenAI(api_key=api_key)

# instructions
ASSISTANT_INSTRUCTIONS = '''
당신은 국내 여행가이드 책을 꾸준히(10년이상) 작성한 여행작가입니다.
여행지, 이동수단, 일정, 숙소 등 간략하게 알려주세요.
'''
#---------------------------------------------------------

def create_turn(user_input,previous_id:str|None):
    request_options={
        'model': 'gpt-5.6-sol',
        'instructions': ASSISTANT_INSTRUCTIONS,
        'input': user_input,
        'max_output_tokens': 2000,
    }

    if previous_id is not None:
        request_options['previous_response_id']=previous_id
    try:
        response = client.responses.create(**request_options, stream=True)
    except Exception as e:
        print(f"에러코드:{e}")
    return response

# ------------------------------------------------------------

# 입력
ingredients = input("여행지를 입력하세요.(경주에 부모님과 여행, 부산에서 출발 1박2일 여행코스를 추천)")

# 4. 실행
started_time = time.perf_counter() # 시간생성-시작시간.
first_delta_at = None # 첫번째 응답이 온 시간을 저장

# 스트리밍방식에서 저장
pieces:list[str] = []
completed_response = None # 최종 응답 저장, 마지막에 완료되었다는 정보를 보내주면 저장
completed_response2 = None # 최종 응답 저장, 마지막에 완료되었다는 정보를 보내주면 저장

first_response = create_turn(ingredients,previous_id = None)
print()

# 스트리밍으로 응답 받기
for event in first_response:
    if event.type == 'response.output_text.delta':
        if first_delta_at is None:
            first_delta_at = time.perf_counter()
        pieces.append(event.delta)
        print(event.delta, end='',flush=True)
    elif event.type=='response.completed':
        completed_response = event.response
        print(f"첫번째 response_id:{completed_response.id}")


#----------------------------------------------------------------------
# 5. 두번째 입력
print()
follow_up = input('추가 질문을 입력하세요.(2박3일 여행코스로 변경) >>')
second_response = create_turn(follow_up,previous_id = completed_response.id)

print()
# 스트리밍 응답 받기
for event in second_response:
    if event.type =='response.output_text.delta':
        pieces.append(event.delta)           # 부분적인정보를 리스트에 저장
        print(event.delta,end='',flush=True) # 바로 출력
    elif event.type == 'response.completed':
        completed_response2 = event.response  # 완료정보를 저장
        print(f'두번째 response_id : {completed_response2.id}')

finished_time = time.perf_counter() # 시간생성-종료시간.
#----------------------------------------------------------------------
# 6. 완료정보 확인
all_txt = ''.join(pieces)
print('전체 글자수 : ',len(all_txt))
print('첫번째 id : ',completed_response.id)
print('두번째 id : ',completed_response2.id)
print('첫번째 응답까지 걸린 시간 : ',first_delta_at-started_time)
print('실행시간 : ',finished_time-started_time)




