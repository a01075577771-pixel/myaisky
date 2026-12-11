from datetime import datetime, timedelta
from pathlib import Path

import os

import requests
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import database

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="myAISky")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR / "static"), name="static")

database.init_db()

DASHBOARD_HTML = (FRONTEND_DIR / "templates" / "dashboard.html").read_text(encoding="utf-8")

# 기상청(KMA) 초단기실황조회 API - https://www.data.go.kr/data/15084084/openapi.do
KMA_SERVICE_KEY = os.getenv("KMA_SERVICE_KEY", "")
KMA_BASE_URL = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtNcst"
DEFAULT_NX = os.getenv("KMA_NX", "55")  # 서울 기준 격자
DEFAULT_NY = os.getenv("KMA_NY", "127")
LOCATION_NAME = os.getenv("KMA_LOCATION_NAME", "서울")  # nx/ny가 가리키는 지역 이름(표시용)


def get_mock_weather() -> dict:
    return {
        "temperature": 18.5,
        "condition": "맑음",
        "humidity": 55,
        "wind_speed": 2.1,
        "precipitation": "강수없음",
        "location": LOCATION_NAME,
        "source": "mock",
        "timestamp": datetime.now().isoformat(),
    }


def fetch_kma_weather(nx: str = DEFAULT_NX, ny: str = DEFAULT_NY) -> dict | None:
    """기상청 초단기실황 API 연동. API 키가 없거나 요청이 실패하면 None을 반환한다."""
    if not KMA_SERVICE_KEY:
        return None

    now = datetime.now()
    # 초단기실황은 매시 40분에 생성되므로, 그 전이면 직전 시각 데이터를 요청한다.
    base_dt = now - timedelta(hours=1) if now.minute < 40 else now
    base_date = base_dt.strftime("%Y%m%d")
    base_time = base_dt.strftime("%H00")

    params = {
        "serviceKey": KMA_SERVICE_KEY,
        "numOfRows": "10",
        "pageNo": "1",
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny,
    }

    try:
        response = requests.get(KMA_BASE_URL, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        return None

    items = data.get("response", {}).get("body", {}).get("items", {}).get("item", [])

    temperature = None
    humidity = None
    pty_code = None
    wind_speed = None
    precipitation = None

    for entry in items:
        category = entry.get("category")
        value = entry.get("obsrValue")
        if category == "T1H":
            temperature = value
        elif category == "REH":
            humidity = value
        elif category == "PTY":
            pty_code = value
        elif category == "WSD":
            wind_speed = value
        elif category == "RN1":
            precipitation = value

    if temperature is None or humidity is None:
        return None

    pty_condition = {"0": "맑음", "1": "비", "4": "비", "2": "비/눈", "3": "눈"}
    condition = pty_condition.get(str(pty_code), "맑음")

    try:
        return {
            "temperature": float(temperature),
            "humidity": int(float(humidity)),
            "condition": condition,
            "wind_speed": float(wind_speed) if wind_speed is not None else None,
            "precipitation": format_precipitation(precipitation),
            "location": LOCATION_NAME,
        }
    except (TypeError, ValueError):
        return None


def format_precipitation(value: str | None) -> str:
    if value in (None, "", "강수없음"):
        return "강수없음"
    try:
        return "강수없음" if float(value) <= 0 else f"{value}mm"
    except ValueError:
        return value


def get_current_weather() -> dict:
    parsed = fetch_kma_weather()
    if parsed:
        parsed["source"] = "kma"
        parsed["timestamp"] = datetime.now().isoformat()
        return parsed
    return get_mock_weather()


@app.get("/api/weather")
def api_weather() -> JSONResponse:
    weather = get_current_weather()
    database.insert_weather_log(
        temperature=weather["temperature"],
        condition=weather["condition"],
        timestamp=weather["timestamp"],
    )
    return JSONResponse(weather)


@app.get("/api/weather/logs")
def api_weather_logs(limit: int = 20) -> JSONResponse:
    return JSONResponse(database.get_weather_logs(limit=limit))


@app.get("/", response_class=HTMLResponse)
def root() -> str:
    return DASHBOARD_HTML
