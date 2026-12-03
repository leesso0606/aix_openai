# 경주에 대한 여행 포스터를 생성하시오
# 파일이름은 직접 입력
# 사이즈도 직접 입력

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI,OpenAIError

import base64
import binascii
from io import BytesIO
from PIL import Image,UnidentifiedImageError

# 1.
BASE_DIR= Path(__file__).resolve().parent/'outputs'

load_dotenv()
api_key = os.getenv("open_ai_key")

# 2. client
client = OpenAI(api_key=api_key)

# 3.
model = 'gpt-image-2'
image_size= '1824x1024'
EXPECTED_SIZE = (1824,1024)
image_quality = 'medium'
base_image_path = BASE_DIR/'image_gyeong-ju.png'
poster_prompt = '''
    대한민국 경주를 소개하는 가로형 여행 포스터를 만들어 주세요.

    해 질 무렵의 동궁과 월지를 배경으로, 따뜻한 조명이 켜진 전각과
    연못에 비친 반영을 화면 오른쪽에 크게 배치해 주세요.
    왼쪽은 짙은 남색의 저녁 하늘과 잔잔한 물결을 배경으로 여백을 남겨 주세요.

    왼쪽 여백에 다음 한글 문구를 넣어 주세요.
    제목 “경주”
    부제 “천년의 시간을 걷다”

    제목은 굵고 크게, 부제는 제목 아래에 작게 배치해 주세요.
    전체는 실제 여행 사진처럼 사실적으로 표현하고,
    남색과 따뜻한 금빛을 중심으로 차분한 분위기를 만들어 주세요.
    위 두 문구 외에는 글자나 로고를 넣지 마세요.
'''.strip()

# ---------------------------------------------------------------------------

# OpenAI 에서 이미지 전달파일은 Base64코드로 넘어옴, 실제 png파일 변환
# 매개변수를 어떤형태로 받는다 -> 바이트로 나간다(어떤형태로 받을지는 안적어도 되지만 적으면 오류 찾기도 쉬움.)

def decode_png(image_base64:str|None,expected_size:tuple[int,int]) -> bytes:
    if not image_base64:
        raise ValueError("이미지가 없습니다. 확인하시길 바랍니다.")

    # try..except를 하는이유 : 에러나도 꺼지지 않게 하기위해서.
    # 이미지 변환
    try:
        #  파이썬에서 제공하는 b64decode 사용
        # decode64코드를 이미지로 변환 / validate=True : 잘되었는지 확인해라
        # 파일로 저장하기 전 단계
        image_bytes = base64.b64decode(image_base64, validate=True)
    except Exception as e:
        print(f"에러코드: {e}")

    # 이미지 확인 ( 예전 with open(...) as f: 형태로 문서읽기 한것과 같은결)
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image.load()
            if image.format !="PNG":
                raise ValueError("반환된 이미지가 PNG가 아닙니다.")
            elif image_size != expected_size :  #이미지 크기 확인
                raise ValueError(f"반환 이미지 크기가 다릅니다.:{image_size}")
    except Exception as e:
            print(f"에러코드: {e}")

    return image_bytes
    # return base64.b64decode(image_base64, validate=True) 와 같은말. 

# ---------------------------------------------------

# 이미지 생성해달라고 모델전달 / Path로 전달(이미지 저장한 위치 전달)

def generate_poster() -> Path:
    started_at = time.perf_counter()    #시작시간
    # response = client.responses.create()  #검색내용 전달받음
    result = client.images.generate(        #이미지생성 전달받음
        model=model,
        prompt= poster_prompt,
        size= image_size,
        quality=image_quality,
        output_format= 'png',
    )
    # result 에서 이미지코드 분리
    image_itme = result.data[0] if result.data else None
    # if result.data: 
    #     image_itme = result.data[0]
    # else:
    #     None 와 같은말임.

    # image_item에서 base64코드를 분리
    image_base64 = getattr(image_itme,'b64_json',None)
    # result에서 받은 base64코드값,(1536,1024)
    image_bytes = decode_png(image_base64,EXPECTED_SIZE)

    # 파일저장 - 폴더생성
    # 폴더를 생성하는데 상위폴더가 없으면 그것도 생성해줘/ 폴더가 있으면 스킵(없으면 에러남)
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    # 파일저장(outputs/'image_science.png')
    base_image_path.write_bytes(image_bytes)
    finished_at = time.perf_counter() -started_at  #종료시간

    # 출력화면
    print(f"생성파일 :{base_image_path.resolve()}")
    print(f"이미지 크기:{image_size}")
    print(f"생성 품질:{image_quality}")
    print(f"소요시간:{finished_at}")

    return base_image_path  # 이미지 저장 위치 리턴 Path


# --------------------------------------------------------------------------

# 실행
def main() ->None:
    try:
        generate_poster()   #프로그램 실행
    except Exception as e:
        print(f"에러코드: {e}")

# 해당파일에서 바로 실행을 하면 main()함수를 실행
if __name__ =="__main__":
    main()

















