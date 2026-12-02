#1. 여행장소 사진
#2. 육아기록지 또는 병상기록지, 범죄현장, 부동산 계약서
# 이미지 분석 프로그램을 구현하시오
# system_instructions
# 이미지를 다음 형식으로 분석해 주세요
# [여행 장소]
# [사진설명]
# [추론]
# [추가확인]...


import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI

import base64
from urllib.parse import urlparse

# 1. 파일 불러오기
LAB_DIR = Path(__file__).resolve().parent
load_dotenv()
api_key=os.getenv("open_ai_key")

# 2. client
client = OpenAI(api_key=api_key)

# 3-3. 모델선정:
model = 'gpt-5.6'
allowed_efforts = {'low','medium','high'} # 이미지품질
allowed_details = {'auto','low','high','original'} # 이미지분석난이도
max_image_bytes = 10*1024*1024  # 업로드 이미지 크기 10MB

system_instructions =(
   "당신은 범죄 현장 분석 및 과학수사 지식을 갖춘 분석전문 AI입니다. "
    "제공된 사건현장 사진을 객관적이고 체계적으로 분석하세요. "
    "사진에서 직접 확인되는 사실과 추론을 명확하게 구분하세요. "
    "확인할 수 없는 정보는 판단 불가로 표시하세요. "
    "범죄 발생 여부나 사망 원인 등을 단정하지 마세요."
)
analysis_prompt='''
다음 항목에 따라 사진을 분석하고 현장 분석 보고서를 작성하세요.

[1. 사진 기본 정보]
- 사진의 전체적인 상황
- 촬영 장소의 유형
- 조명 및 이미지 선명도
- 분석 가능한 범위

[2. 현장 환경 분석]
- 주변 환경 및 공간 구조
- 물체의 배치 및 상태
- 파손 및 훼손 여부
- 평상시와 다른 것으로 의심되는 요소

[3. 주요 증거 및 흔적]
- 사진에서 관찰되는 주요 물체
- 물체의 위치 및 특징
- 혈흔, 발자국, 오염 등으로 의심되는 흔적
- 각 흔적의 확인 필요 사항

[4. 인물 및 행동 분석]
- 인물의 수
- 인물의 위치, 복장, 자세
- 사진에서 직접 관찰 가능한 행동

[5. 사건 가설]
- 발생했을 가능성이 있는 상황
- 각 가설의 근거
- 다른 상황일 가능성
- 가설별 불확실성

[6. 추가 조사 사항]
- 추가로 필요한 사진
- 확보해야 할 증거
- 전문 감식이 필요한 항목
- 현재 사진만으로 확인할 수 없는 정보

[7. 종합 분석]
- 주요 관찰 결과 요약
- 핵심 확인 사항
- 분석의 한계

모든 분석은 사진에서 확인할 수 있는 정보를 기반으로 작성하세요.
확인된 사실과 추정 내용을 구분하세요.
'''
# ------------------------------------------------
# 사용자 입력 체크
def validate_options(effort:str,detail:str) -> tuple[str,str]:
    normalized_effort = effort.strip().lower() # 'low','medium','high'   LOW
    normalized_detail = detail.strip().lower()

    if normalized_effort not in allowed_efforts:
        raise ValueError("'low','medium','high'중에 선택해 주세요. ")
    if normalized_detail not in allowed_details:
        raise ValueError("'auto','low','high','original' 중에 선택해 주세요. ")

    return normalized_effort, normalized_detail

# --------------------------------------------------------

# api응답 추론 토큰 사용량 체크
def extract_reasoning_token(response:object) -> int:
    usage = getattr(response,'usage',None)  # api전체 사용량
    output_details = getattr(usage,'output_tokens_details',None) # 출력토큰 정보
    return getattr(output_details,'reasoning_tokens',0) or 0     # 추론에 사용된 토큰정보 / 없으면 0으로 출력

# ---------------------------------------------------

# open ai 이미지 분석 전달--????
def analyze_image(image_source:str,effort:str,detail:str) -> tuple[str,float,int]:
    effort,detail = validate_options(effort,detail) # 입력정보체크
    started_at = time.perf_counter() # 시작시간

    # 모델정보전달 - open ai전달
    response = client.responses.create(
        model = model,
        reasoning={'effort':effort},   # 추론수준 - 정밀하게 추론할지
        instructions = system_instructions,
        input = [
            {
                'role':'user',
                'content':[
                    {'type': 'input_text','text':analysis_prompt},
                    {
                        'type':'input_image',
                        'image_url':image_source,
                        'detail':detail,            # 이미지분석 난이도
                    },
                ],
            }
        ],
        # 실습이미지에 대한 응답을 서버측 대화상태로 보관하지 않음.
        store = False
    )

    # 종료시간 - 시작시간
    elapsed = time.perf_counter() - started_at

    # 정상종료가 되지 않았으면 에러처리
    if response.status != 'completed':
        details = getattr(response,'incomplete_details',None)
        reason = getattr(details,'reason','모름')
        raise RuntimeError(f'응답이 완료되지 않았습니다.:{reason}')

    # 정상적인 결과
    result_text = response.output_text.strip()

    # 추론에 사용된 토큰 수
    reasoning_tokens = extract_reasoning_token(response)
    return result_text,elapsed,reasoning_tokens   # 추론결과,경과시간,토큰수

#----------------------------------------------------------
# 입력정보 : url 체크
def validate_web_url(image_url:str) -> str:
    cleaned_url = image_url.strip()    # 공백제거
    if any(charactor.isspace() for charactor in cleaned_url): # 공백확인
        raise ValueError('URL에는 공백을 포함할 수 없습니다.')

    parsed = urlparse(cleaned_url)  # urlparse : url 파싱하는 함수

    if parsed.scheme not in {'http','https'} or not parsed.netloc:
        raise ValueError('http,https로 시작하는 URL주소를 입력하세요.')

    return cleaned_url

#---------------------------------------------------
# 입력정보 : 로컬이미지 경로 체크
def resolve_local_path(raw_path:str) -> Path:
    cleaned_path = raw_path.strip().strip("")

    candidate = Path(cleaned_path).expanduser() # 실제 경로로 변환
    if not candidate.is_absolute(): # 절대경로인지 확인
        candidate = LAB_DIR / candidate
    return candidate.resolve()  # 절대경로로 변환해서 return

#-----------------------------------------------------------
# 이미지 파일 형식 체크
def detect_image_mime(image_bytes):
    # 파일 확장자가 제대로 되어 있는지 확인 jpg,png.webp 3가지
    # endwith('.jpg') -> .png
    if image_bytes.startswith(b"\xff\xd8\xff"):  # jpg:byte코드 시작
        return 'image/jpg'
    if image_bytes.startwith(b"\x89PNG\r\n\x1a\n"): # png
        return 'image/png'
    if (
        len(image_bytes) >=12
        and image_bytes.startwith(b"RIFF")
        and image_bytes[8:12] == b"WEBP"
    ):
        return 'image/webp'

    raise ValueError ('실제 형식이 jpg,png,webp가 아닙니다. 제대로 된 이미지를 등록해 주세요.')

#------------------------------------------------------------------

# Base64 파일변환 / open ai로 전달할 data변환해야 함.
def to_data_url(image_path:Path) -> str:
    image_size = image_path.stat().st_size   # 파일용량확인
    if image_size == 0:
        raise ValueError('빈 이미지 입니다.')
    if image_size > max_image_bytes:         # 10MB
        raise ValueError('최대 이미지 크기는 10MB입니다.')

    # 이미지 파일 바이너리 데이터 읽음
    image_byte = image_path.read_bytes()
    # 이미지 형식이 맞는지 확인 - jpg,png,webp
    mime_type = detect_image_mime(image_byte)
    # base64 인코딩
    encoded = base64.b64encode(image_byte).decode('ascii')

    # data:image/png;base64,didfaldfiejldfladfadf....
    return f'data:{mime_type};base64,{encoded}'

#---------------------------------------------------------
# 프로그램 시작
def main() -> None:
    try:
        mode = input('입력방식을 선택하세요.(url/file): ').strip().lower()
        effort = input(
            '추론수정을 선택하세요.(low/medium/high, 기본 medium): ').strip().lower()
        detail = input(
            '세부수준을 선택하세요.(auto/low/high/original, 기본 high): ').strip().lower()
        effort = effort or 'medium'
        detail = detail or 'high'

        # 이미지 링크 입력 / url 또는 file
        if mode == 'url':
            # http,https인지 확인, location 포함되어 있는지 확인
            image_source = validate_web_url(input('이미지 url입력 : '))
        elif mode == 'file':
            # 상대경로이면 절대경로로 변경, jpg,png,webp인지 체크
            image_path = resolve_local_path(input('로컬 이미지 경로입력 : '))
            # base64 변경
            image_source = to_data_url(image_path)
        else:
            raise ValueError('입력방식은 url 또는 file 만 가능합니다.')

        # 모델 전달 - openai 데이터 전달 / 분석결과,경과시간,사용토큰수
        result,elapsed,reasoning_tokens = analyze_image(
            image_source = image_source,
            effort = effort,
            detail = detail,
        )

        # 출력부분
        print()
        print('[ 분석결과 ]')
        print(result)
        print('[ 추론수준 ]')
        print(effort)
        print('[ 이미지 세부수준 ]')
        print(detail)
        print('[ 소요시간 ]')
        print(f'{elapsed:.2f} 초')
        print('[ 추론토큰 ]')
        print(reasoning_tokens)

    except Exception as e:
        print(f'에러코드 : {e}')

# 현재파일에서 시작하면 처음으로 main() 함수를 바로 시작해 줌.
# 실행한 위치의 이름이 __main__이면 main() 실행함.
if __name__ == '__main__':
    main()