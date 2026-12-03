# 음성파일을 올리면 음성을 text문자로 변환저장

# 기획자: 현재 서비스 기획안과 주요 기능 정의를 완료했습니다. 사용자 요구사항을 반영하여 화면 설계를 진행하고 있습니다.
# 개발자: 기본적인 시스템 개발은 약 70% 완료되었습니다. 현재 OpenAI API 연동과 데이터 처리 기능을 구현하고 있으며, 
# 일부 오류 수정이 필요한 상황입니다.
# 비밀문서 담당은 기획실 홍길동이 담당하고 있고, 전화번호는 010-1234-5678 입니다. -> 음성녹음하기


import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI,OpenAIError

import wave #wav파일 정보 확인

# 1. 변수지정
LAB_DIR = Path(__file__).resolve().parent
BASE_DIR = LAB_DIR.parent
INPUT_PATH = LAB_DIR/'input'/'meting_sample.wav'    #음성파일위치
OUTPUT_DIR= LAB_DIR/'outputs'
BASELINE_PATH = OUTPUT_DIR/'base.txt'   #음성파일->txt파일 저장

# 음성파일 25mb
MAX_AUDIO_BYTES = 25_000_000
SUPPORTED_SUFFIXES ={'.mp3','.mp4','.mpeg','.mpga','.m4a','.wav','.webm'}

# --------------------------------------------------------------

# 2. 파일불러오기/openAI 연결
def create_client()->OpenAI:
    load_dotenv(BASE_DIR/'.env')
    api_key = os.getenv("open_ai_key")
    return OpenAI(api_key=api_key)

client = create_client()
# print(client)

# ------------------------------------------

# 음성파일 체크 -지원형식, 크기, 정보반황

def vaildate_audio_file()-> dict[str,int|float]:
    if not INPUT_PATH.is_file():
        raise FileNotFoundError("파일이 존재하지 않습니다.")

    suffix = INPUT_PATH.suffix.lower()  #파일 확장자를 가져옴. aaa.wav....
    # 파일 확장자 체크
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError("지원되는 오디오가 아닙니다.")

    size_bytes = INPUT_PATH.stat().st_size  #파일의 속성을 가져와 파일크기를 가져와라
    # 파일 사이즈 확인
    if size_bytes>MAX_AUDIO_BYTES:
        raise ValueError("오디오 파일은 25mb이하여야 합니다.")

    # 음성분석 확인
    metadata:dict[str,int|float] = {'size_bytes':size_bytes}
    if suffix == 'wav':
        try:
            # 오디오 정보 추출
            with wave.open(str(INPUT_PATH),'rb') as wav_file:
                frame_rate = wav_file.getframerate()    #초당샘플링 44,100hz
                frame_count = wav_file.getnframes()     #전체프레임 수

        except Exception as e:
            print(f"에러코드:{e}")












