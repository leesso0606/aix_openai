from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import date
import pandas as pd
import time

# 1. 크롬 실행
driver = webdriver.Chrome()

url = "https://www.koreabaseball.com/Record/Player/HitterBasic/Basic1.aspx"

season_id = "cphContents_cphContents_cphContents_ddlSeason_ddlSeason"
series_id = "cphContents_cphContents_cphContents_ddlSeries_ddlSeries"
prefix = "cphContents_cphContents_cphContents_playerProfile_"

players = {}
data = []

# 엑셀 컬럼 지정
excel_columns = [
    "player_id", "name", "birthday", "height", "weight",
    "position", "salary", "collected_date", "팀명",
    "AVG", "G", "PA", "AB", "R", "H",
    "2B", "3B", "HR", "TB", "RBI",
    "SB", "CS", "SAC", "SF",
    "BB", "IBB", "HBP", "SO", "GDP",
    "SLG", "OBP", "E", "SB%", "MH",
    "OPS", "RISP", "PH-BA"
]

try:
    # 2. KBO 접속
    driver.get(url)
    time.sleep(3)

    # 3. 2026년 선택: 년도 선택
    season = Select(driver.find_element(By.ID, season_id))
    season.select_by_value("2025")
    time.sleep(3)

    # 4. 정규시즌 선택
    series = Select(driver.find_element(By.ID, series_id))
    series.select_by_visible_text("KBO 정규시즌")
    time.sleep(3)

    # 5. 1~2페이지 선수 목록 수집
    for page in range(1, 3):

        if page == 2:
            old_row = driver.find_element(
                By.CSS_SELECTOR, "tbody tr"
            )

            driver.find_element(By.LINK_TEXT, "2").click()

            WebDriverWait(driver, 20).until(
                EC.staleness_of(old_row)
            )

        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, 'tbody a[href*="playerId="]')
            )
        )

        soup = BeautifulSoup(driver.page_source, 'lxml')
        trs = soup.select("tbody tr")

        print(f"{page}페이지 선수 수: {len(trs)}")

        for tr in trs:

            a = tr.select_one('a[href*="playerId="]')

            if a is None:
                continue

            name = a.get_text(strip=True)
            href = a["href"]
            player_id = href.split("playerId=")[1]
            detail_url = urljoin(url, href)

            players[player_id] = [name, detail_url]

    print("전체 수집 대상:", len(players))
    print("-" * 50)

    # 6. 선수 상세 페이지 접속
    for player_id, info in players.items():

        name, detail_url = info

        driver.get(detail_url)

        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located(
                (By.ID, prefix + "lblBirthday")
            )
        )

        time.sleep(1)

        soup2 = BeautifulSoup(driver.page_source, 'lxml')

        # 7. 선수 상세정보 가져오기
        birthday = soup2.find("span", id=prefix + "lblBirthday")
        height_weight = soup2.find("span", id=prefix + "lblHeightWeight")
        position = soup2.find("span", id=prefix + "lblPosition")
        salary = soup2.find("span", id=prefix + "lblSalary")

        birthday = birthday.get_text(strip=True) if birthday else None
        height_weight = height_weight.get_text(strip=True) if height_weight else None
        position = position.get_text(strip=True) if position else None
        salary = salary.get_text(strip=True) if salary else None

        # 8. 연봉 원본 확인
        print("연봉 원본:", name, salary)

        # 연봉 숫자로 변환 (만원 단위)
        if salary:
            salary = salary.replace("만원", "").replace(",", "").strip()
            salary = int(salary) if salary.isdigit() else None

        # 9. 신장과 체중 분리
        height = None
        weight = None

        if height_weight and "/" in height_weight:
            height, weight = height_weight.split("/")
            height = height.replace("cm", "").strip()
            weight = weight.replace("kg", "").strip()

        # 10. 선수 기본정보 저장
        player = {
            "player_id": player_id,
            "name": name,
            "birthday": birthday,
            "height": height,
            "weight": weight,
            "position": position,
            "salary": salary,
            "collected_date": date.today().isoformat()
        }

        # 11. 기본 성적과 추가 성적 수집
        tables = soup2.select("table.tbl.tt")

        for table in tables:

            ths = table.find_all("th")
            columns = [th.get_text(strip=True) for th in ths]

            # 기본 성적 및 추가 성적 테이블 구분
            if (
                ("팀명" in columns and "AVG" in columns and "PA" in columns)
                or
                ("BB" in columns and "OPS" in columns and "PH-BA" in columns)
            ):

                tbody = table.find("tbody")

                if tbody is None:
                    continue

                rows = tbody.find_all("tr")

                if len(rows) != 1:
                    continue

                tds = rows[0].find_all("td")

                if len(columns) != len(tds):
                    continue

                # 컬럼명과 성적 연결
                for col, td in zip(columns, tds):
                    if col not in player:
                        player[col] = td.get_text(strip=True)

        # 12. 선수 데이터 추가
        data.append(player)

        print(f"[{len(data)}/{len(players)}] {player_id} {name} {salary}")
        print("-" * 50)

        time.sleep(2)

finally:

    # 13. 브라우저 종료
    driver.quit()

    # 14. DataFrame 생성 (컬럼 순서 고정)
    df = pd.DataFrame(data, columns=excel_columns)

    # 15. 숫자형 데이터 변환
    number_columns = [
        "height", "weight", "salary",
        "AVG", "G", "PA", "AB", "R", "H",
        "2B", "3B", "HR", "TB", "RBI",
        "SB", "CS", "SAC", "SF",
        "BB", "IBB", "HBP", "SO", "GDP",
        "SLG", "OBP", "E", "SB%", "MH",
        "OPS", "RISP", "PH-BA"
    ]

    for col in number_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 16. 선수 ID 중복 제거
    df = df.drop_duplicates(subset=["player_id"])

    # 17. 엑셀 저장
    df.to_excel(
        "KBO_2025_players.xlsx",
        sheet_name="2025정규시즌",
        index=False
    )

    print("=" * 50)
    print("전체 수집 인원:", len(df))
    print("연봉 수집 성공:", df["salary"].notna().sum())
    print("연봉 누락 인원:", df["salary"].isna().sum())
    print("엑셀 저장 완료")