# 경주여행 사진을 입력받아 , 이미지 활용해서
# 경주여행 포스터를 생성하시오.

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI,OpenAIError

import base64
from urllib.parse import urlparse
import binascii
from io import BytesIO 
from PIL import Image,UnidentifiedImageError

# 1.
BASE_DIR= Path(__file__).resolve().parent/'outputs'

load_dotenv()
api_key = os.getenv("open_ai_key")

# 2. client
client = OpenAI(api_key=api_key)

# 3. 모델설정( 설정이 많아서 따로 빼기) -> 지정한 변수
# 이미지 생성 설정
model = 'gpt-image-2'
image_size= '1824x1024'
EXPECTED_SIZE = (1824,1024)
image_quality = 'medium'
base_image_path = BASE_DIR/'image_gyeong-ju2.png'
poster_prompt = '''
    주어진 사진을 토대로 대한민국 경주를 소개하는 가로형 여행 포스터를 만들어 주세요.

    왼쪽 여백에 다음 한글 문구를 넣어 주세요.
    제목 “경주”
    부제 “천년의 시간을 걷다”

    제목은 굵고 크게, 부제는 제목 아래에 작게 배치해 주세요.
    전체는 실제 여행 사진처럼 사실적으로 표현하고,
    따뜻한 금빛과 과거와 현대가 어우러지도록 차분한 분위기를 만들어 주세요.
    위 두 문구 외에는 글자나 로고를 넣지 마세요.
'''.strip()

# 이미지 모델 전달 설정
model2='gpt-5.6'
allowed_efforts = 'medium'   #이미지 품질
allowed_details = 'high'  #이미지 분석 난이도
max_image_bytes = 10*1024*1024              #업로드 이미지 크기10MB

system_instructions = (
    "당신은 여행 포스터 제작을 돕는 사진 분석가입니다. "
    "첨부 사진에서 직접 보이는 요소를 바탕으로 디자인 지시를 작성하세요. "
    "촬영 장소나 건물 이름은 확실한 근거가 없으면 단정하지 마세요."
)

analysis_prompt='''
첨부 사진을 활용해 경주 가로형 여행 포스터를 만들려고 합니다.
이미지 생성 모델에 전달할 디자인 지시를 항목마다 한 문장으로 작성해 주세요.

[살릴 요소]
사진에 보이는 한옥 지붕, 돌길, 노을 중 어떤 요소를 살릴지 정해 주세요.

[구도]
원본 사진을 가로로 확장해 왼쪽에는 제목과 부제를 넣을 여백을 만들고,
오른쪽에는 한옥 거리와 돌길이 잘 보이도록 배치해 주세요.

[정리할 요소]
기존 간판 글씨와 로고는 지우고, 높은 빌딩과 멀리 보이는 탑은
한옥 거리보다 덜 눈에 띄도록 정리해 주세요.
'''.strip()

# -------------------------------------------------------------------------

# open ai 에게 이미지 분석 전달
def analyze_image(image_source:str,effort:str,detail:str) -> tuple[str,float,int]:
    started_at = time.perf_counter()    #시작시간

    # 모델정보전달 - open ai 전달
    response = client.responses.create(
        model=model2,
        reasoning = {'effort':effort},   #추론수준 - 정밀하게 추론할지
        instructions = system_instructions,
        input=[
            {
                'role':"user",
                'content':[
                    {'type':'input_text','text':analysis_prompt},
                    {
                        'type':'input_image',
                        'image_url':image_source,
                        'detail': detail    #이미지 분석 난이도
                    },
                ],
            },
        ],
    # 실습이미지에 대한 응답을 서버측 대화상태로 보관하지 않음.(로그에 저장 안함, 학습을 안하겠다는 건 아님)
    store = False
    )
    # 종료시간 - 시작시간
    elapsed = time.perf_counter()  - started_at

    # 정상종료가 되지 않았으면 에러처리
    if response.status!= 'completed':
        detail=getattr(response,'incompleted_details',None)
        reason = getattr(detail,'reason','모름')
        raise RuntimeError(f"응답이 완료되지 않았습니다.:{reason}")

    # 정상적인 결과
    result_text = response.output_text.strip()

    return result_text,elapsed

# ----------------------------------------------------------------------------------

# 입력정보 : 로컬이미지 경로 체크
def resolve_local_path(raw_path:str)->Path:
    cleaned_path = raw_path.strip().strip("")
    return Path(cleaned_path).expanduser().resolve()


# --------------------------------------------------------------------

# 이미지 파일 형식 체크
def detect_image_mini(image_bytes):
    # 파일 확장자가 제대로 되어 있는지 확인 :jpg,png,webp 3가지
    if image_bytes.startswith(b"\xff\xd8\xff"): #jpg:byte코드 시작
        return ' image/jpg'
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"): #png
        return 'image/png'
    if(
        len(image_bytes)>=12
        and image_bytes.startswith(b"RIFF")
        and image_bytes[8:12]==b"WEBP"
    ):
        return 'image/webp'

    raise ValueError("실제 형식이 jpg,png,webp가 아닙니다. 제대로 된 이미지를 등록해주세요")

# --------------------------------------------------

# openai로 전달할 data변환해야함.
def to_data_url(image_path:Path) -> str:
    image_size = image_path.stat().st_size #파일 용량 확인
    if image_size ==0:
        raise ValueError("빈 이미지 입니다.")
    if image_size > max_image_bytes :
        raise ValueError('최대 이미지 크기은 10MB입니다.')
    # 이미지 파일 바이너리 데이터 읽음
    image_byte = image_path.read_bytes()
    # 이미지 형식이 맞는지 확인
    mime_type = detect_image_mini(image_byte)
    # base64 인코팅
    encoded = base64.b64encode(image_byte).decode('ascii')

    # data:image/png;bsse64
    return f"data:{mime_type};base64,{encoded}"

# -------------------------------------------------------------

# Open AI 에서 이미지전달파일은 Base64코드로 넘어옴, 실제 png파일 변환
def decode_png(image_base64:str|None,expected_size:tuple[int,int]) -> bytes:
    if not image_base64:
        raise ValueError('이미지가 없습니다. 확인하시기 바랍니다.')

    # 이미지 변환
    try:
        # 파이썬에서 제공하는 b64decode 사용
        # base64코드를 이미지로 변환 / validate=True : 검증확인
        # 파일로 저장하기 전 단계
        image_bytes = base64.b64decode(image_base64, validate=True)
    except Exception as e:
        print(f'에러코드 : {e}')

    # 이미지 확인
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image.load()
            if image.format != 'PNG':
                raise ValueError('반환된 이미지가 PNG 형식이 아닙니다.')
            if image.size != expected_size: # 이미지 크기 확인
                raise ValueError(f'반환 이미지 크기가 다릅니다. :{image.size}')
    except Exception as e:
        print(f'에러코드 : {e}')

    return image_bytes

# ----------------------------------------------------------------------

# 이미지 생성해달라고 모델전달 / 이미지 저장한 위치 전달
def generate_poster() -> Path:
    started_at = time.perf_counter() # 시작시간
    # reponse = client.responses.create() # 검색내용 전달받음
    result = client.images.generate(      # 이미지생성 전달받음
        model = model,
        prompt = poster_prompt,
        size = image_size,
        quality = image_quality,
        output_format = 'png',
    )

    # result 이미지코드를 분리
    image_item = result.data[0] if result.data else None
    # if result.data:
    #     image_item = result.data[0]
    # else:
    #     image_item = None

    # image_item에서 base64코드를 분리
    image_base64 = getattr(image_item,'b64_json',None)
    # result받은 base64코드값,(1536,1024)
    image_bytes = decode_png(image_base64,EXPECTED_SIZE)

    # 파일저장
    # 폴더생성 - 상위폴더가 없으면 그것도 생성, 폴더가 존재하면 에러를 내지 말고 스킵
    BASE_DIR.mkdir(parents=True,exist_ok=True)
    base_image_path.write_bytes(image_bytes)  # 파일저장(outputs/'image_science.png')
    finished_at = time.perf_counter() - started_at

    # 출력화면
    print(f'생성파일 : {base_image_path.resolve()}')
    print(f'이미지 크기 : {image_size}')
    print(f'생성 품질 : {image_quality}')
    print(f'소요시간 : {finished_at}')

    return base_image_path  # 이미지 저장위치 리턴 Path


# ------------------------------------------------------------------------------------

# 실행
def main() -> None:
    try:
        # 이미지 링크 입력
        effort = allowed_efforts
        detail = allowed_details
        image_path = resolve_local_path(input("로컬이미지 경로입력: "))
        image_source = to_data_url(image_path)

        # 사진데이터->openai 전달
        result = analyze_image(
            image_source= image_source,
            effort=effort,
            detail=detail
        )
        print(result)

        # 이미지 생성부분
        generate_poster() # 프로그램 실행
    except Exception as e:
        print(f'에러코드 : {e}')


if __name__ == '__main__':
    main()








