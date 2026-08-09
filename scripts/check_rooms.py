import os
import sys
import re
import requests
from bs4 import BeautifulSoup


URL = (
    "https://m.kensington.co.kr/reservation/result_room"
    "?search_bran_cd=RKT01"
    "&search_stay_start_dt=2026-08-15"
    "&search_stay_end_dt=2026-08-16"
    "&search_room_cnt=1"
    "&search_people_adult_cnt=2"
    "&search_people_adult_cnts=2"
    "&search_people_child_cnt=0"
    "&search_people_child_cnts=0"
    "&search_people_infant_cnt=0"
    "&search_people_infant_cnts=0"
    "&search_code_type="
    "&search_code="
)


ROOM_KEYWORDS = [
    "스튜디오",
    "디럭스",
    "프리미어",
    "로얄스위트",
    "켄싱턴",
    "키즈",
    "룸",
    "객실",
]

RESERVATION_KEYWORDS = [
    "예약하기",
    "예약",
    "선택",
]

SOLD_OUT_KEYWORDS = [
    "예약마감",
    "예약 마감",
    "판매마감",
    "판매 마감",
    "SOLD OUT",
    "Sold Out",
]


def set_output(name, value):
    output_file = os.environ.get("GITHUB_OUTPUT")

    if output_file:
        with open(output_file, "a", encoding="utf-8") as f:
            f.write(f"{name}={value}\n")


def normalize(text):
    return re.sub(r"\s+", " ", text or "").strip()


headers = {
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) "
        "Version/18.0 Mobile/15E148 Safari/604.1"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
    "Referer": "https://m.kensington.co.kr/",
}


try:
    response = requests.get(
        URL,
        headers=headers,
        timeout=30,
        allow_redirects=True,
    )
    response.raise_for_status()

except Exception as e:
    print(f"[ERROR] 페이지 조회 실패: {e}")
    sys.exit(1)


response.encoding = response.apparent_encoding or "utf-8"

soup = BeautifulSoup(response.text, "html.parser")
page_text = normalize(soup.get_text(" ", strip=True))

print("HTTP:", response.status_code)
print("Final URL:", response.url)
print("HTML length:", len(response.text))


# ==========================================================
# 1. 설악비치 자체 객실 탐지
# ==========================================================

room_candidates = []

for tag in soup.find_all(["div", "li", "section", "article"]):

    text = normalize(tag.get_text(" ", strip=True))

    if len(text) < 20 or len(text) > 2500:
        continue

    if not any(keyword in text for keyword in ROOM_KEYWORDS):
        continue

    price_values = []

    for match in re.findall(r"([\d,]+)\s*원", text):
        try:
            value = int(match.replace(",", ""))

            if value >= 10000:
                price_values.append(value)

        except ValueError:
            pass

    if not price_values:
        continue

    clickable_texts = []

    for clickable in tag.find_all(["a", "button"]):

        clickable_text = normalize(
            clickable.get_text(" ", strip=True)
        )

        if clickable_text:
            clickable_texts.append(clickable_text)

    has_reservation_action = any(
        any(
            keyword in clickable_text
            for keyword in RESERVATION_KEYWORDS
        )
        for clickable_text in clickable_texts
    )

    if not has_reservation_action:
        continue

    is_sold_out = any(
        keyword.lower() in text.lower()
        for keyword in SOLD_OUT_KEYWORDS
    )

    if is_sold_out:
        continue

    room_candidates.append(
        {
            "text": text[:500],
            "prices": sorted(set(price_values)),
            "buttons": clickable_texts[:10],
        }
    )


unique_rooms = []
seen_rooms = set()

for candidate in room_candidates:

    key = candidate["text"]

    if key in seen_rooms:
        continue

    seen_rooms.add(key)
    unique_rooms.append(candidate)


primary_available = len(unique_rooms) > 0


# ==========================================================
# 2. 예약 가능한 근처 지점 탐지
# ==========================================================

nearby_available = (
    "예약가능한 근처 지점" in page_text
    or "예약 가능한 근처 지점" in page_text
)


nearby_candidates = []


# 예:
# 켄싱턴리조트 설악밸리 약 9km
# 켄싱턴호텔 평창 약 106km

nearby_pattern = re.compile(
    r"(켄싱턴(?:리조트|호텔)\s*[가-힣A-Za-z0-9]+)"
    r".{0,40}?"
    r"약\s*(\d+)\s*km"
)


for name, distance in nearby_pattern.findall(page_text):

    name = normalize(name)

    if "설악비치" in name:
        continue

    nearby_candidates.append(
        {
            "name": name,
            "distance": int(distance),
        }
    )


unique_nearby = []
seen_nearby = set()

for item in nearby_candidates:

    key = (item["name"], item["distance"])

    if key in seen_nearby:
        continue

    seen_nearby.add(key)
    unique_nearby.append(item)


unique_nearby.sort(
    key=lambda x: x["distance"]
)


nearby_names = ", ".join(
    f'{item["name"]} 약 {item["distance"]}km'
    for item in unique_nearby[:10]
)


# 근처 지점 문구는 있는데 이름 추출이 실패해도
# 알림 자체는 발생시키기
if nearby_available and not nearby_names:
    nearby_names = "예약 가능한 근처 켄싱턴 지점 있음"


# ==========================================================
# 최종 상태
# ==========================================================

if primary_available:
    alert_type = "primary"
    available = True

elif nearby_available:
    alert_type = "nearby"
    available = True

else:
    alert_type = "none"
    available = False


set_output(
    "available",
    "true" if available else "false"
)

set_output(
    "primary_available",
    "true" if primary_available else "false"
)

set_output(
    "nearby_available",
    "true" if nearby_available else "false"
)

set_output(
    "alert_type",
    alert_type
)

set_output(
    "nearby_names",
    nearby_names
)

set_output(
    "url",
    URL
)


print("")
print("========================================")
print("설악비치 자체 객실:", primary_available)
print("근처 예약 가능 지점:", nearby_available)
print("Alert type:", alert_type)
print("설악비치 후보 수:", len(unique_rooms))
print("근처 지점:", nearby_names or "없음")
print("========================================")


if primary_available:

    print("")
    print("🚨 설악비치 자체 객실이 감지되었습니다.")

elif nearby_available:

    print("")
    print("🟡 설악비치는 없지만 근처 지점 객실이 감지되었습니다.")

else:

    print("")
    print("현재 설악비치 및 예약 가능한 근처 지점이 없습니다.")
