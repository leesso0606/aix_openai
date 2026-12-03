# openai 사용
# stream
# 멀티턴
# pydantic, 모더레이션
# 이미지분석
# 이미지생성 -수정, 추가
# 음성파일 확인


# 이미지 생성
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI,OpenAIError

# 이미지 생성 관련-----------------------------------------------------
import base64
import binascii
from io import BytesIO  #메모리에서 이미지를 체크할 수 있는 라이브러리/ 파일 다운로드
from PIL import Image,UnidentifiedImageError    #이미지파일 열기, 크기체크 / 인식오류처리

# 1. 파일 불러오기
# 파일 저장 위치확인
LAB_DIR= Path(__file__).resolve().parent    #C:\workspace\openai\aix_openai\p1203 -> 파일의 절대위치를 알려줌(resolve())
BASE_DIR = LAB_DIR.parent   # C:\workspace\openai\aix_openai -> 위에 parent.parent로 하는거랑 같은말
# outputs 폴더는 없는 상태 - 생성 후 저장
OUTPUT_DIR= Path(__file__).resolve().parent/'outputs'   #C:\workspace\openai\aix_openai\p1203\outputs

load_dotenv()
api_key = os.getenv('open_ai_key')
# print(api_key)

#2. client 생성
client=OpenAI(api_key=api_key)

# 3. 모델설정( 설정이 많아서 따로 빼기) -> 지정한 변수
model = 'gpt-image-2'
image_size = '1536x1024'
EXPECTED_SIZE = (1536,1024) # 생성된 이미지 사이즈 확인
image_quality = 'medium'    #이미지 생성 품질(high 등 변경가능)
base_image_path = OUTPUT_DIR/'image_science.png'    #이미지 저장 경로 및 파일이름

poster_prompt ='''
    중학교 봄 과학 축제 포스터에 사용할 글자가 없는 가로형 배경 일러스트.
    밝은 아이보리 배경, 파란 격자무늬 모서리, 망원경, 행성 모형,
    현미경, 새싹이 자라는 친환경 실험 장치가 조화롭게 배치되어 있다.
    깔끔한 평면 벡터와 부드러운 3차원 질감을 결합하고,
    위쪽에는 나중에 제목을 넣을 넓고 깨끗한 여백을 남긴다.
    오른쪽 아래에는 나중에 새 요소를 추가할 수 있도록 단순한 빈 공간을 남긴다.
    글자, 숫자, 학교 로고, 워터마크, 사람 얼굴은 넣지 않는다.
'''.strip()


# ---------------------------------------------------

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
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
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


    














