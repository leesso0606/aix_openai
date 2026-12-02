import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
import base64
from urllib.parse import urlparse

from pydantic import BaseModel, Field

# -------------------------------------------------------------
# 1. 파일 불러오기
LAB_DIR = Path(__file__).resolve().parent
load_dotenv()
api_key=os.getenv("open_ai_key")

# 2. client
client = OpenAI(api_key=api_key)

# 3-4. 모델선정
model = 'gpt-5.6'
allowed_efforts = {'low','medium','high'} # 이미지품질
allowed_details = {'auto','low','high','original'} # 이미지분석난이도
max_image_bytes = 10*1024*1024  # 업로드 이미지 크기 10MB

# ai의 역할과 공통규칙만 작성
system_instructions = (
    "당신은 식재료 분석 및 요리 추천 전문가입니다. "
    "사진에서 확인된 식재료를 우선 활용하세요. "
    "확인하기 어려운 재료와 수량은 미확인으로 표시하세요. "
    "사진에 없는 재료는 추가 필요 재료로 구분하세요. "
    "사진만으로 식재료의 섭취 가능 여부를 단정하지 마세요. "
    "모든 결과는 한국어로 작성하세요."
)

#  실제로 수행할 작업
analysis_prompt = (
    "사진 속 식재료의 종류, 수량을 분석하세요. "
    "확인된 식재료를 활용하여 가능한 경우 요리를 2개 이상 추천하세요. "
    "보유 재료만으로 만들 수 있는 요리를 우선 추천하세요."
)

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

# 이미지에서 식별한 재료
class Ingredient(BaseModel):
    name: str = Field(description="식재료 이름")
    quantity: str = Field(description="사진에서 확인 가능한 예상 수량, 확인 불가 시 미확인")

#  달라지는 정보
class Activity(BaseModel):
    title: str = Field(description="요리 제목")
    ingredients: list[str] = Field(description="이 요리에 필요한 재료와 양. 사진에 없는 재료는 추가 재료로 표시")
    cooking_time: int = Field(description="예상 조리 시간(분)", ge=0,le=60)
    servings: int = Field(description="조리 인분")
    steps: list[str] = Field(
        min_length=2,
        max_length=5,
        description="단계별 조리 순서(2~5개의 단계)")
    

# 전체에 적용되는 정보
class LessonPlan(BaseModel):
    detected_ingredients: list[Ingredient] = Field(description="이미지에서 식별한 식재료 목록")
    unidentified_items: list[str] = Field(description="정확하게 식별하지 못한 물체 또는 식재료")
    recipes: list[Activity] = Field(
        description="보유 식재료를 최대한 활용한 추천 요리 2개",
        min_length=2,
    )
    unused_ingredients: list[str] = Field(description="추천 요리 전체에서 사용하지 않은 식재료")
    precautions: list[str] = Field(description="조리 시 주의사항")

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

# 이미지 파일 형식 체크
def detect_image_mime(image_bytes):
    # 파일 확장자가 제대로 되어 있는지 확인 jpg,png.webp 3가지
    # endwith('.jpg') -> .png
    if image_bytes.startswith(b"\xff\xd8\xff"):  # jpg:byte코드 시작
        return 'image/jpg'
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"): # png
        return 'image/png'
    if (
        len(image_bytes) >=12
        and image_bytes.startswith(b"RIFF")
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

# 모더레이션: 사용자 입력에 위험하거나 부적절한 내용이 있는지 확인
def is_flagged(image_url:str)->bool: #리턴 타입:bool
    # 사용자 입력 체크
    try:                                        #모욕, 혐오발언, 폭력적 글, 성적, 자살, 불법행위 등등 필터링함
            moderation=client.moderations.create(
                model= 'omni-moderation-latest',    # 모더레이션 모델: Openai 에서 제공됨.
                input=[{"type": "image_url", 
                        "image_url": {"url": image_url}}],
            )

    except Exception as e:
        print("에러코드:",e)
        raise RuntimeError('모더레이션 체크 실패')
    return moderation.results[0].flagged    #위험한 내용이면 True, 아니면 False

# -----------------------------------------------------
def analyze_image(image_source:str,effort:str,detail:str) -> tuple[LessonPlan,float,int]:
    effort,detail = validate_options(effort,detail) # 입력정보체크
    started_at = time.perf_counter() # 시작시간

    # 모델정보전달 - open ai전달
    response = client.responses.parse(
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
        text_format=LessonPlan,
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
    result_text = response.output_parsed
    if result_text is None:
        raise RuntimeError("요리 추천 결과를 받지 못했습니다.")

    # 추론에 사용된 토큰 수
    reasoning_tokens = extract_reasoning_token(response)
    return result_text,elapsed,reasoning_tokens   # 추론결과,경과시간,토큰수


#----------------------------------------------------------

# 6. 프로그램 실행
def main() -> None:
    try:
        mode = input("입력 방식을 선택하세요 (url/file): ").strip().lower()
        effort = input(
            "추론 수준을 선택하세요 (low/medium/high, 기본 medium): "
        ).strip().lower()
        detail = input(
            "이미지 세부 수준을 선택하세요 (auto/low/high/original, 기본 high): "
        ).strip().lower()
        effort = effort or "medium"
        detail = detail or "high"

        # 이미지 링크 입력 / url 또는 file
        if mode == "url":
            # http,https인지 확인, location 포함되어 있는지 확인
            image_source = validate_web_url(input("이미지 URL: "))
        elif mode == "file":
            # 상대경로이면 절대경로로 변경, jpg,png,webp인지 체크
            image_path = resolve_local_path(input("로컬 이미지 경로: "))
            # base64 변경
            image_source = to_data_url(image_path)
        else:
            raise ValueError("입력 방식은 url 또는 file만 가능합니다.")

        if is_flagged(image_source):
            print("사진이 모더레이션 검사에 걸려 분석을 중단합니다.")
            return

        # 모델 전달 - openai 데이터 전달 / 분석결과,경과시간,사용토큰수
        result, elapsed, reasoning_tokens = analyze_image(
            image_source=image_source,
            effort=effort,
            detail=detail,
        )

        # 출력부분
        for index,recipe in enumerate(result.recipes, start=1):
            print(f"\n[{index}번 요리추천]")
            print(f"[요리제목] {recipe.title}")
            print(f"[요리재료] {', '.join(recipe.ingredients)}")
            print(f"[요리시간] {recipe.cooking_time}분")
            print("[요리순서]")
            for number, step in enumerate(recipe.steps, start=1):
                print(f"{number}. {step}")

        print(f"\n[추론수준] {effort}")
        print(f"[이미지 세부수준] {detail}")
        print(f"[소요시간] {elapsed:.2f}초")
        print(f"[추론토큰] {reasoning_tokens}개")

    except (OSError, ValueError, RuntimeError, openai.APIError) as error:
        print(f"오류: {error}")


if __name__ == "__main__":
    main()












