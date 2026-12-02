# 숫자를 입력해서 합계를 계산하는 프로그램을 만드시오

# # 1. try..except : 일단 에러로 시스템이 꺼지지 않고 서비스를 진행하도록 임시코드
# while True:
#     try:
#         num1 = int(input("첫 번째 정수를 입력하세요. >> "))
#         num2 = int(input("두 번째 정수를 입력하세요. >> "))
#         print(num1+num2)
#     except Exception as e:
#         print(f"에러코드:{e}")
#         continue



# # 2.
# while True:
#     num1 = input('첫번째 숫자를 입력하세요.>> ')
#     if num1.isdigit():
#         num1 = int(num1)
#     else:
#         print('숫자만 입력 가능합니다.')
#         continue

#     num2 = input('두번째 숫자를 입력하세요.>> ')
#     if num2.isdigit():
#         num2 = int(num2)
#     else:
#         print('숫자만 입력 가능합니다.')
#         continue
#     print(f'합계 : {num1+num2}')
    

# 3.
from urllib.parse import urlparse   #url분리
cleaned_url = "https://www.naver.com/1.jpg?id=aaa"
parsed = urlparse(cleaned_url)  #urlparse : url을 파싱하는 함수
print(parsed)
# ParseResult(scheme='https', netloc='www.naver.com', path='/1.jpg', params='', query='id=aaa', fragment='')
# http :일반텍스트(평문)로 전송되어 중간에 가로채면 내용을 읽거나 변조하기 쉬움
# https : 데이터를 암호화 해 전송, 가로채도 내용을 알 수 없음.