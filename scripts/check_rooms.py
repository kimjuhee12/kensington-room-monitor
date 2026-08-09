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


def set_output(name, value):
    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as f:
            f.write(f"{name}={value}\n")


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
text = soup.get_text(" ", strip=True)

print("HTTP:", response.status_code)
print("Final URL:", response.url)
print("HTML length:", len(response.text))
print("Text length:", len(text))


# 로그인 화면이나 비정상 페이지 여부
login_keywords = [
    "로그인이 필요",
    "로그인 후",
]

if any(keyword in text for keyword in login_keywords):
    print("[ERROR] 로그인 화면으로 이동한 것으로 보입니다.")
    sys.exit(1)


# 객실이 없을 때 주로 나타날 수 있는 문구
sold_out_keywords = [
    "예약 가능한 객실이 없습니다",
    "예약가능한 객실이 없습니다",
    "판매 가능한 객실이 없습니다",
    "잔여 객실이 없습니다",
    "잔여객실이 없습니다",
    "객실이 없습니다",
    "예약 마감",
    "예약마감",
    "판매마감",
    "SOLD OUT",
    "Sold Out",
]


# 실제 예약 선택 과정에서 나타날 가능성이 높은 문구
available_keywords = [
    "예약하기",
    "객실선택",
    "객실 선택",
    "상품선택",
    "상품 선택",
    "예약 가능",
    "예약가능",
    "잔여",
]


sold_out_found = [
    keyword for keyword in sold_out_keywords
    if keyword.lower() in text.lower()
]

available_found = [
    keyword for keyword in available_keywords
    if keyword.lower() in text.lower()
]


# 가격표시도 보조 신호로 사용
price_matches = re.findall(
    r"(?:₩|￦)\s?[\d,]+|[\d,]+\s?원",
    text
)


print("Sold-out keywords:", sold_out_found)
print("Available keywords:", available_found)
print("Prices found:", price_matches[:20])


# 명시적인 마감 문구가 있으면 우선 마감으로 판단
if sold_out_found and not (
    "예약하기" in available_found
    or "예약 가능" in available_found
    or "예약가능" in available_found
):
    available = False

# 예약 버튼/가능 문구 + 가격이 같이 잡히면 가능성이 높다고 판단
elif available_found and price_matches:
    available = True

# '예약하기'가 직접 노출된 경우
elif "예약하기" in text and not sold_out_found:
    available = True

else:
    available = False


set_output("available", "true" if available else "false")
set_output("url", URL)


if available:
    print("")
    print("========================================")
    print("🚨 잔여객실 가능성 감지!")
    print("켄싱턴리조트 설악비치")
    print("2026-08-15 ~ 2026-08-16")
    print("성인 2명 / 객실 1개")
    print(URL)
    print("========================================")
else:
    print("")
    print("현재 예약 가능한 객실을 확인하지 못했습니다.")
