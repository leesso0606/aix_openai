# 여행검색
# 여행지를 입력하면 
# 여행제목, 여행기간, 교통편, 숙소, 일정, 여행장소, 이동시간, 식사 장소,...
# 규격화된 형식으로 출력하시오(Pydantic json 형태로 리턴받아 출력하시오.)
# 모더레이션도 포함해서 구현하시오.

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
from pydantic import BaseModel, Field

# 일정마다 달라지는 정보
class Activity(BaseModel):
    day: int = Field(ge=1, description="여행 일차")
    place: str = Field(description="여행 장소")
    minutes:int = Field(ge=1,le=60, description="1분이상 60분 이하의 활동 시간(분) 및 이동시간")
    transport: str = Field(description="이동수단")
    food:list[str]=Field(description="식당명")
    steps : list[str] = Field(description="세부 활동 내용")
    safety_note:str = Field(description="안전과 개인정보 보호 안내")

# 여행 전체에 적용되는 정보
class LessonPlan(BaseModel):
    duration: str = Field(description="여행 기간(예: 2박 3일)")
    who: str = Field(description="누구와 함께")
    when: str = Field(description="여행 시기")
    where: str = Field(description="여행 지역")
    transport: str = Field(description="여행지까지 가는 교통편")
    accommodation: list[str] = Field(description="숙소 목록")
    activities: list[Activity] = Field(
        min_length=1,
        max_length=2,
        description="날짜별 세부 여행 일정"
    )

# ------------------------------------------------------------
# 1. 파일 불러오기
load_dotenv()
api_key = os.getenv("open_ai_key")

# 2. OpenAI 객채 생성
client = OpenAI(api_key=api_key)

# --------------------------------------
# 모더레이션
def is_flagged(text:str):
    try:
        moderation = client.moderations.create(
            model= 'omni-moderation-latest',
            input= text
        )

    except Exception as e:
        print(f'에러코드 : {e}')
        raise RuntimeError('모더레이션 체크 실패')
    return moderation.results[0].flagged

# -------------------------------------------

# 3. 데이터 입력
def read_safe_request(prompt:str):
    user_request = input(prompt).strip()
    if not user_request:
        raise ValueError("입력되지 않았습니다. 다시 입력해주세요.")
    if is_flagged(user_request):
        print("제한단어, 위험한 내용이 포함되었습니다. 시스템을 종료합니다.다시 실행해주세요.")
        raise SystemExit(0)
    return user_request

# ---------------------------------------

# 4. 모더레이션 검사
try:
    first_request = read_safe_request(
        '가고싶은 여행지와 동행인, 여행시기, 여행기간을 말씀해주세요(예: 9월에 부모님과 함께 경주로 2박3일)'
    )
    print('첫번째 입력내용 안전검사 : 통과')
except Exception as e:
    print(f'에러코드 : {e}')

# ------------------------------------------
# 캐시 기능 : 여행 설계 공통 정책 및 업무지침
CACHE_POLICY_LINE = (
    "여행 일정은 여행 기간, 동반자, 계절, 여행지를 고려합니다. "
    "여행 장소의 위치와 이동 동선을 고려하여 효율적으로 구성합니다. "
    "교통수단, 이동시간, 숙소, 식사 장소를 포함합니다. "
    "활동 시간과 휴식 시간을 현실적으로 배분합니다. "
    "날씨에 따른 대체 일정을 고려하고 안전에 유의합니다. "
    "확인되지 않은 장소나 정보는 임의로 생성하지 않습니다."
)
# 캐시 적용을 위한 고정 접두사 생성
CACHE_REFERENCE = '\n'.join(
    f'공통여행설계기준 : {index:02d}:{CACHE_POLICY_LINE}'
    for index in range(1, 26)
)

DEVELOPER_GUIDE = f'''
    당신은 전문 여행 일정 설계 전문가이며 국내 여행가이드 책을 꾸준히(10년이상) 작성한 여행작가입니다.
    반드시 LessonPlan 스키마를 따릅니다.
    여행 기간에 맞춰 일차별 일정을 작성합니다.
    여행 장소, 교통편, 이동시간, 숙소, 식사 장소를 포함합니다.
    이동시간과 활동시간은 현실적으로 구성합니다.
    확인되지 않은 정보는 임의로 작성하지 않습니다.

    [공통 여행 설계 참고 자료]
    {CACHE_REFERENCE}
'''.strip()

CACHE_KEY = 'travel_planner_v1'
# ------------------------------------------

def build_cashed_input(user_request:str)->list[dict[str,object]]:
    '''고정 cash정보를 접두사로 붙여서, 사용자 input과 함께 전달'''
    return[
        {
            'type':'message',
            'role':'developer',
            'content':[
                {
                    'type':'input_text',
                    'text':DEVELOPER_GUIDE,
                    'prompt_cache_breakpoint':{'mode':'explicit'},

                }
            ],
        },
        {
            'type':'message',
            'role':'user',
            'content':[
                {
                    'type':'input_text',
                    'text':user_request   # 사용자 입력내용 - 모더레이션 완료후
                }
            ],
        },
    ]

# ------------------------------------------

def create_lesson_plan(user_request:str):
    try:
        response = client.responses.parse(
            model='gpt-5.6',
            input= build_cashed_input(user_request),
            text_format=LessonPlan,
            max_output_tokens=3000,
            prompt_cache_key=CACHE_KEY
        )
    except:
        raise RuntimeError('구조화된 여행일정을 만들지 못했습니다.')

    plan = response.output_parsed   
    if plan is None:
        raise RuntimeError('구조화된 여행일정을 만들지 못했습니다.')

    return response,plan

# ------------------------------------------------
# Pydantic 객체를 변수에 맞게 출력
def print_lesson_plan(label:str, plan:LessonPlan):
    print()
    print(f'{label}')
    print(f'동행인 : {plan.who}')
    print(f'여행 시기/기간 : {plan.when}/{plan.duration}')
    print(f'여행 지역 : {plan.where}')
    print(f'여행 숙소 : {plan.accommodation}')

    for index,activity in enumerate(plan.activities,start=1):
        print()
        print(f'{index}. : {activity.day}')
        print(f'여행장소 : {activity.place}')
        print(f'이동수단(이동시간) : {activity.transport}({activity.minutes})')
        print(f'식사장소 : {activity.food}')
        print(f'세부활동내용 : {activity.steps}')
    print()


# ------------------------------------------------

# 캐시 사용량
def get_cache_metrics(response) -> tuple[int,int]:
    ''' 응답에서 캐시 읽기와 쓰기 토큰 '''
    input_details = getattr(response.usage,'input_tokens_details',None)
    if input_details is None:
        return 0,0
    cached_tokens = getattr(input_details,'cached_tokens',0) or 0
    cache_write_tokens = getattr(input_details,'cache_write_tokens',0) or 0
    return cached_tokens,cache_write_tokens

# -------------------------------------------

# 결과 출력
try:
    first_response,first_plan = create_lesson_plan(first_request)
except Exception as e:
    print(f'에러코드 : {e}')

print_lesson_plan('첫번째 구조화 여행일정',first_plan)
first_cached_tokens, first_cache_write_tokens = get_cache_metrics(first_response)

print()
print('[ 첫번째 요청 캐시 사용량 ]')
print(f'캐시 읽기 토큰 : {first_cached_tokens}')
print(f'캐시 쓰기 토큰 : {first_cache_write_tokens}')

#----------------------------------------------------------------
# 두번째 요청
try:
    # 모더레이션 검사
    second_request = read_safe_request('\n두번째 가고싶은 여행지와 동행인, 여행시기, 여행기간을 말씀해주세요>> ')
    print('두번째 입력 안전 검사 : 통과')
    # 모델요청
    second_response, second_plan = create_lesson_plan(second_request)
except Exception as e:
    print(f'에러코드 : {e}')

# 화면 출력
print_lesson_plan('두번째 구조화 여행일정',second_plan)
second_cached_tokens, second_cache_write_tokens = get_cache_metrics(second_response)

print()
print('[ 두번째 요청 캐시 사용량 ]')
print(f'캐시 읽기 토큰 : {second_cached_tokens}')
print(f'캐시 쓰기 토큰 : {second_cache_write_tokens}')