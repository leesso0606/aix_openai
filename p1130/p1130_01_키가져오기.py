# import os
# from dotenv import load_dotenv

# # .env 파일 가져오기 : 같은 폴더내에 있을 때
# load_dotenv()
# # 키를 가져옴
# open_ai_key = os.getenv('open_ai_key')
# ora_conn =  os.getenv('ora_conn')
# print('open_ai_api:', os.getenv('open_ai_key'))
# print('ora_conn:', os.getenv('ora_conn'))



import os
from dotenv import load_dotenv
from pathlib import Path

# 현재파일의 위치 : 다른 폴더에 있을 때
# BASE_DIR= Path(__file__)          # c:\workspace\openai\aix_openai\p1130\p1130_01_키가져오기.py

# c:\workspace\openai\aix_openai 
BASE_DIR= Path(__file__).parent.parent
print(BASE_DIR)

load_dotenv(BASE_DIR/'.env')
# 키를 가져옴
open_ai_key = os.getenv('open_ai_key')
ora_conn =  os.getenv('ora_conn')
print('open_ai_api:', os.getenv('open_ai_key'))
print('ora_conn:', os.getenv('ora_conn'))