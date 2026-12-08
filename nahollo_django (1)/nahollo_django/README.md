# 나홀로요리 — Django 프로젝트

1~2인 가구를 위한 요리 추천 · 1인분 식재료 배송 서비스 (AIX 팀 프로젝트 시연용)

## 실행 방법 (VS Code 터미널)

```bash
# 1. 가상환경 (선택)
python -m venv venv
venv\Scripts\activate          # 맥/리눅스: source venv/bin/activate

# 2. 설치
pip install -r requirements.txt     # Django + Pillow(사진) + openai(냉장고 사진 분석)

# 3. DB 만들기 — 앱 5개를 한 번에 makemigrations 해야 해요 (서로 참조해서)
python manage.py makemigrations member recipe shop planner board
python manage.py migrate

# 4. 가상 데이터 넣기 (재료 70 · 레시피 35 · 상품 137(밀키트 24) · 공지/FAQ · 예시 후기 6)
python manage.py load_seed

# 5. 관리자 계정 (상품·주문·레시피 관리용)
python manage.py createsuperuser

# 6. 실행 → http://127.0.0.1:8000
python manage.py runserver

# 7. 검증 · 테스트 (24개)
python manage.py test
```

### 이전 버전에서 업데이트할 때 (이미 migrate 해 둔 경우)

새 테이블(fridge_photo)과 새 칸(product.recipe, review.image, review.is_sample)이 생겼어요. 모두 비워 둘 수 있는 칸이라 질문 없이 진행돼요.

```bash
python manage.py makemigrations recipe shop board
python manage.py migrate
python manage.py load_seed      # 밀키트 · 예시 후기 넣기
```

## 냉장고 사진 추천 (이미지 분석) 설정

- 화면: 메뉴 **냉장고 사진 추천** (`/recipe/photo/`)
- 흐름: 사진 올리기 → 저장(`media/fridge/`, fridge_photo 테이블) → 이미지 분석 → 찾은 채소 확인·수정 → 재료 일치율 상위 **2가지** 추천 → (로그인 시) '추천받은 요리'에 '사진 분석'으로 저장
- 이미지 분석: `recipe/vision.py` 의 `analyze()` — OpenAI 비전 모델(기본 `gpt-4o-mini`)에 사진과 우리 채소 목록을 보내고, 돌아온 이름 중 **목록에 있는 것만** 남겨요.
- API 키 넣기 (수업에서 쓰던 키):

```bash
# Windows PowerShell
$env:OPENAI_API_KEY="sk-..."
# Windows cmd
set OPENAI_API_KEY=sk-...
# 그 다음 같은 터미널에서
python manage.py runserver
```

- 키가 없거나 오류가 나면 **시연 모드**: 사진은 저장되고, 사진 속 채소를 사용자가 직접 골라 추천받아요.
- 키 없이 시연할 때는 화면 아래 **시연용 예시 사진 1~3**을 누르면 미리 정해 둔 분석 결과로 바로 추천이 나와요 (`static/img/fridge/1~3.jpg`, `data/seed.json` 의 `fridge_samples`).

## 앱 구성 (ERD 테이블과 같은 이름)

| 앱 | 테이블 | 화면 |
|---|---|---|
| member | member, fridge | 로그인 · 회원가입 · 마이페이지(회원정보, 선호 설정, 나의 냉장고, 추천받은 요리, 찜, 주문내역) |
| recipe | ingredient, recipe, recipe_ingredient, recipe_step, recipe_tag, recommend_history, wishlist, fridge_photo | 메인, 메뉴추천 AI, 냉장고 사진 추천, 레시피 상세, 보관 가이드 |
| shop | product(식재료 · 밀키트), cart, orders, order_item | 1인분 장보기(식재료/밀키트 탭), 밀키트 상세, 장바구니, 주문서 |
| planner | meal_plan | 식단 플래너 (주간 식단 / #남은재료이용하기) |
| board | review, notice, inquiry | 커뮤니티(요리 후기), 고객센터(공지 · FAQ · 1:1 문의) |

## 핵심 로직 위치

- `recipe/services.py` → `recommend()` : 재료 일치율 계산 (핵심 재료 2점, 나머지 1점, 기본 양념 제외), 필터 · 해시태그 · 안 먹는 재료 제외, 정렬
- `recipe/services.py` → `ai_note()` : "AI 한마디" 규칙 기반 설명. **OpenAI API를 붙일 때 이 함수만 바꾸면 돼요.**
- `planner/services.py` → `build_plan()` : 남은 재료를 가장 많이 쓰는 요리부터 고르고, 새로 산 채소·달걀 등은 다음 요일 요리에 이어 쓰는 월~금 식단
- `shop/services.py` → `product_for()` : 재료 + 인분 → 판매 상품 찾기
- `recipe/vision.py` → `analyze()` : 냉장고 사진 → 채소 이름 (OpenAI / 시연 모드)
- `recipe/services.py` → `photo_top2()` : 사진에서 찾은 채소로 추천 2가지, `for_you()` : 메인 '나를 위한 추천'
- `recipe/tests.py` : 일치율 · 사진 업로드 · 추천 2개 · 밀키트 · 메인 화면 테스트

## 메인 화면 구성

기획전 배너 → 냉장고 사진 추천 띠 → 냉장고 털기 → 오늘 뭐 해먹지? → 나를 위한 추천(로그인 시) → 재료별로 찾기 → 딱 한 번 먹을 만큼(식재료) → 오늘의 밀키트 → 제철 재료 기획전 → 사용후기 → 식단 플래너 · 보관 가이드

- 사용후기의 '예시' 표시 후기는 `load_seed` 가 넣는 **시연용 예시 후기**예요 (로그인할 수 없는 예시 회원 sample_1~6). 실제 서비스에서는 지우고 쓰세요.

## 사진 넣기

- 사진은 `data/images/` 에 있고, `python manage.py load_seed` 를 실행하면 `media/` 로 복사돼서 화면에 연결돼요. **사진이 안 보이면 이 명령을 다시 실행하세요.** 끝에 "사진 108장을 연결했어요"가 나오면 정상이에요.
- 파일 이름은 Windows에서 깨지지 않게 번호로 되어 있어요. 어떤 번호가 어떤 사진인지는 `data/images/사진목록.csv` 를 보세요.
  - 요리: `data/images/recipes/r001.jpg` (r + 레시피 번호 3자리)
  - 재료 상품: `data/images/products/i001.jpg` (i + 재료 번호 3자리 — 그 재료의 1인분·2인분·3~4인분 상품에 모두 들어가요)
  - 재료가 아닌 상품(간식): `data/images/products/p071.jpg` (p + 상품 번호 3자리)
  - 한글 이름(`양파.jpg`)으로 넣어도 찾지만, 압축을 풀 때 이름이 깨질 수 있어서 번호를 권해요.
- 관리자 화면(/admin)에서 상품·레시피마다 직접 올려도 돼요.
- 메인 배너 사진은 `static/img/banner/1.jpg ~ 4.jpg` 예요 (load_seed 없이 바로 보여요).

## 알아둘 점

- 레시피 · 상품 · 가격 · 보관 기간은 모두 **가상 데이터**예요 (`data/seed.json`). 공공데이터(식품안전나라 레시피 DB 등)로 바꿀 때는 `recipe/management/commands/load_seed.py` 만 고치면 돼요.
- 결제는 가상이에요. 주문하면 '결제완료' 상태로 저장되고, 마이페이지 주문내역의 [다음 단계 (시연)] 버튼이나 관리자 화면에서 배송 상태를 바꿀 수 있어요.
- DB는 SQLite예요. 수업에서 MySQL/Oracle을 쓰면 `nahollo/settings.py` 의 `DATABASES` 만 바꾸면 돼요.
- 아이디는 Django 기본 `username` 필드를 써요 (ERD의 login_id).
- 디자인 CSS는 `static/css/` 에 있어요 (웹 프로토타입과 같은 파일).
