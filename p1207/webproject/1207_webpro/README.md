# 1207_webpro · 나홀로 요리 추천 사이트

기획 PPT의 세이지 키친 시안으로 만든 Django 수업용 웹 사이트입니다. 바깥 프로젝트 폴더는 `1207_webpro`입니다. Python 패키지 이름은 숫자로 시작할 수 없어 내부 설정 폴더는 `webpro_1207`을 사용합니다.

## Windows에서 실행

압축을 풀고 VS Code에서 `1207_webpro` 폴더를 엽니다. 터미널에서 `manage.py`가 있는 위치를 확인한 뒤 PowerShell에 아래 명령을 순서대로 실행합니다. Python 3.13을 기준으로 작성했습니다.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

브라우저에서 [http://127.0.0.1:8000](http://127.0.0.1:8000)을 엽니다. `seed_demo`는 수업용 예시 레시피 6개와 가상 판매 상품을 등록합니다. 시연 DB는 SQLite에 생성됩니다.

## 사진과 영수증 AI 인식

1. VS Code에서 `.env`를 열어 `OPENAI_API_KEY=` 뒤에 본인의 OpenAI API 키를 입력합니다. 수업 코드의 `open_ai_key` 이름도 읽습니다.
2. `OPENAI_MODEL`의 기본값은 이미지 입력과 구조화 출력을 지원하는 `gpt-5.4-mini`입니다. 설정을 바꾼 후 서버를 다시 시작합니다.
3. 화면 아래 **사진 촬영**에서 **냉장고 사진** 또는 **영수증**을 선택합니다. JPG·PNG·WEBP를 최대 10MB까지 분석하며 등록 전에 사진을 미리 볼 수 있습니다.
4. 인식한 재료명과 수량을 수정한 뒤 요리 추천을 받거나, 로그인하고 냉장고에 저장합니다. 영수증에 없는 수량과 기한은 직접 입력할 수 있습니다. 업로드 원본은 서버 DB에 저장하지 않습니다.

키 설정 전에도 **직접 입력 → 요리 추천**, 레시피, 장보기 기능을 이용할 수 있습니다. 사진 분석은 API 사용량에 따라 비용이 발생할 수 있습니다.

## 화면 및 코드 위치

| 앱 | 화면·기능 |
| --- | --- |
| `home` | 홈, 기한 임박, 최신 레시피 후기 |
| `pantry` | AI 인식(`ai.py`), 재료 확인, 냉장고 저장·수정·삭제 |
| `recipes` | 1·2인분, 요리 유형, 조리 시간 조건별 추천, 찜, 레시피 등록 |
| `shop` | 식재료·밀키트, 장바구니, 배송 정보, 모의 주문 |
| `reviews` | 사진과 별점 후기 등록·상세 |
| `accounts` | 회원가입·로그인, 내 레시피와 주문 내역 |

앱마다 `templates/앱이름/` 아래에 HTML을 둡니다. 공통 레이아웃과 CSS는 `home/templates/home/base.html`에, 화면 전용 CSS와 JavaScript는 해당 화면의 HTML에 넣었습니다.

추천은 저장된 레시피를 비교해 최대 두 개를 표시합니다. 수량 비교에는 동일 단위와 g↔kg, ml↔L를 사용하며 단위를 바꿀 수 없거나 수량을 모르면 사용자 확인을 요청합니다. 등록 사진과 냉장고 양이 겹칠 수 있으므로 동일 재료·단위의 임시 수량과 저장 수량을 비교해 큰 쪽을 사용합니다. 시연 주문에는 실제 결제·배송 연동이 없습니다.

## 테스트

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
```

테스트는 사진·영수증 API 요청과 응답을 가상 응답으로 검증합니다. 실제 인식 품질 확인에는 본인의 API 키와 테스트 이미지가 필요합니다.
