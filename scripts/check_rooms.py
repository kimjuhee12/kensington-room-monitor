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
    "&search_bran_nm=%EC%BC%84%EC%8B%B1%ED%84%B4%EB%A6%AC%EC%A1%B0%ED%8A%B8+%EC%84%A4%EC%95%85%EB%B9%84%EC%B9%98"
    "&ros_arr_ap_seq="
    "&ros_dep_ap_seq="
    "&sel_first=16DMV"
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
    "마감",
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

print("HTTP:", response.status_code)
print("Final URL:", response.url)
print("HTML length:", len(response.text))


candidates = []

for tag in soup.find_all(["div", "li", "section", "article"]):
    text = normalize(tag.get_text(" ", strip=True))

    if len(text) < 20 or len(text) > 2500:
        continue

    has_room_name = any(keyword in text for keyword in ROOM_KEYWORDS)

    if not has_room_name:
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
        clickable_text = normalize(clickable.get_text(" ", strip=True))

        if clickable_text:
            clickable_texts.append(clickable_text)

    has_reservation_action = any(
        any(keyword in clickable_text for keyword in RESERVATION_KEYWORDS)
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

    candidates.append(
        {
            "text": text[:500],
            "prices": sorted(set(price_values)),
            "buttons": clickable_texts[:10],
        }
    )


unique_candidates = []

seen = set()

for candidate in candidates:
    key = candidate["text"]

    if key in seen:
        continue

    seen.add(key)
    unique_candidates.append(candidate)


available = len(unique_candidates) > 0


print("")
print("Detected room candidates:", len(unique_candidates))

for index, candidate in enumerate(unique_candidates[:10], start=1):
    print("")
    print(f"[ROOM {index}]")
    print("Prices:", candidate["prices"])
    print("Buttons:", candidate["buttons"])
    print("Text:", candidate["text"])


set_output("available", "true" if available else "false")
set_output("url", URL)
set_output("room_count", str(len(unique_candidates)))


if available:
    print("")
    print("========================================")
    print("🚨 실제 예약 가능 객실 후보 감지")
    print("켄싱턴리조트 설악비치")
    print("2026-08-15 ~ 2026-08-16")
    print("성인 2명 / 객실 1개")
    print("감지 객실 수:", len(unique_candidates))
    print(URL)
    print("========================================")
else:
    print("")
    print("현재 실제 예약 가능한 객실 영역을 확인하지 못했습니다.")
