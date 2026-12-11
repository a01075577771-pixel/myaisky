from datetime import datetime
import os

import requests
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="myAISky")
app.mount("/images", StaticFiles(directory="images"), name="images")

# 기상청(KMA) 초단기실황조회 API - https://www.data.go.kr/data/15084084/openapi.do
KMA_API_KEY = os.getenv("KMA_API_KEY", "")
KMA_BASE_URL = "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtNcst"
DEFAULT_NX = os.getenv("KMA_NX", "60")  # 서울 종로구 기준 격자
DEFAULT_NY = os.getenv("KMA_NY", "127")


def get_mock_weather() -> dict:
    return {
        "temperature": 18.5,
        "condition": "맑음",
        "humidity": 55,
        "source": "mock",
        "timestamp": datetime.now().isoformat(),
    }


def fetch_kma_weather(nx: str = DEFAULT_NX, ny: str = DEFAULT_NY) -> dict | None:
    """기상청 초단기실황 API 연동 초안. API 키가 없거나 요청이 실패하면 None을 반환한다."""
    if not KMA_API_KEY:
        return None

    base_date = datetime.now().strftime("%Y%m%d")
    base_time = datetime.now().strftime("%H00")

    params = {
        "serviceKey": KMA_API_KEY,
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

    for entry in items:
        category = entry.get("category")
        value = entry.get("obsrValue")
        if category == "T1H":
            temperature = value
        elif category == "REH":
            humidity = value
        elif category == "PTY":
            pty_code = value

    if temperature is None or humidity is None:
        return None

    pty_condition = {"0": "맑음", "1": "비", "4": "비", "2": "비/눈", "3": "눈"}
    condition = pty_condition.get(str(pty_code), "맑음")

    try:
        return {
            "temperature": float(temperature),
            "humidity": int(float(humidity)),
            "condition": condition,
        }
    except (TypeError, ValueError):
        return None


def get_current_weather() -> dict:
    parsed = fetch_kma_weather()
    if parsed:
        parsed["source"] = "kma"
        parsed["timestamp"] = datetime.now().isoformat()
        return parsed
    return get_mock_weather()


@app.get("/api/weather")
def api_weather() -> JSONResponse:
    return JSONResponse(get_current_weather())


@app.get("/", response_class=HTMLResponse)
def root() -> str:
    return DASHBOARD_HTML


DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<title>myAISky</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: 'Segoe UI', 'Apple SD Gothic Neo', sans-serif;
    color: #333;
    background-image: url('/images/sky.jpg');
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
    min-height: 100vh;
    padding: 32px 24px;
  }
  .wrap { max-width: 1100px; margin: 0 auto; }
  .card {
    background: rgba(248, 245, 238, 0.92);
    border-radius: 18px;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.18);
    padding: 24px 28px;
  }
  header.card {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;
  }
  header h1 { margin: 0; font-size: 28px; letter-spacing: 1px; }
  header p { margin: 4px 0 0; color: #777; font-size: 14px; }
  .badge {
    background: #2ecc71;
    color: white;
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 600;
  }
  .stats-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 16px;
    margin-bottom: 20px;
  }
  .stat-box {
    text-align: center;
    padding: 16px;
  }
  .stat-box .value { font-size: 22px; font-weight: 700; }
  .stat-box .label { font-size: 12px; color: #888; margin-top: 4px; }
  .main-row {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    margin-bottom: 20px;
  }
  .weather-card h2, .log-card h2 { margin-top: 0; font-size: 16px; }
  .temp-display { font-size: 48px; font-weight: 700; margin: 12px 0 4px; }
  .condition { color: #666; font-size: 14px; }
  .trend-bars {
    display: flex;
    align-items: flex-end;
    gap: 8px;
    height: 80px;
    margin-top: 20px;
  }
  .trend-bars .bar {
    flex: 1;
    background: linear-gradient(to top, #6ab0de, #a8d8f0);
    border-radius: 6px 6px 0 0;
  }
  .log-card {
    background: #2b2d31;
    color: #e8e8e8;
    border-radius: 18px;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.18);
    padding: 24px 28px;
  }
  .log-card h2 { color: #f0f0f0; }
  .log-list {
    font-family: 'Consolas', monospace;
    font-size: 12.5px;
    line-height: 1.8;
    max-height: 220px;
    overflow-y: auto;
  }
  .log-list .ok { color: #6adf8c; }
  .log-list .warn { color: #f0c15c; }
  .control-panel {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .control-panel .buttons { display: flex; gap: 10px; }
  button {
    border: none;
    border-radius: 10px;
    padding: 10px 18px;
    font-size: 14px;
    cursor: pointer;
    background: #333;
    color: white;
  }
  button.secondary { background: #999; }
  button:hover { opacity: 0.85; }
</style>
</head>
<body>
<div class="wrap">

  <header class="card">
    <div>
      <h1>myAISky</h1>
      <p>AI Weather &amp; Agent Monitoring Dashboard</p>
    </div>
    <span class="badge">24/7 Sandbox Active</span>
  </header>

  <div class="card stats-row">
    <div class="stat-box"><div class="value" id="stat-temp">--</div><div class="label">현재 기온</div></div>
    <div class="stat-box"><div class="value" id="stat-humidity">--</div><div class="label">습도</div></div>
    <div class="stat-box"><div class="value" id="stat-source">--</div><div class="label">데이터 소스</div></div>
    <div class="stat-box"><div class="value" id="stat-sync">--</div><div class="label">마지막 동기화</div></div>
  </div>

  <div class="main-row">
    <div class="card weather-card">
      <h2>실시간 기상 데이터 분석</h2>
      <div class="temp-display" id="temp-display">--℃</div>
      <div class="condition" id="condition-display">상태 불러오는 중...</div>
      <div class="trend-bars">
        <div class="bar" style="height: 40%;"></div>
        <div class="bar" style="height: 55%;"></div>
        <div class="bar" style="height: 48%;"></div>
        <div class="bar" style="height: 70%;"></div>
        <div class="bar" style="height: 62%;"></div>
        <div class="bar" style="height: 80%;"></div>
      </div>
    </div>

    <div class="log-card">
      <h2>AI 에이전트 실시간 로그</h2>
      <div class="log-list" id="log-list">
        <div class="ok">[INFO] 대시보드 초기화 완료</div>
      </div>
    </div>
  </div>

  <div class="card control-panel">
    <div>
      <strong>Manual Control Panel</strong>
      <p style="margin:4px 0 0; color:#888; font-size:13px;">데이터 동기화 및 리포트 생성을 수동으로 실행합니다.</p>
    </div>
    <div class="buttons">
      <button onclick="syncWeather()">데이터 동기화</button>
      <button class="secondary" onclick="generateReport()">리포트 생성</button>
    </div>
  </div>

</div>

<script>
function addLog(message, level) {
  const list = document.getElementById('log-list');
  const line = document.createElement('div');
  line.className = level;
  line.textContent = '[' + new Date().toLocaleTimeString() + '] ' + message;
  list.prepend(line);
}

async function syncWeather() {
  try {
    const res = await fetch('/api/weather');
    const data = await res.json();
    document.getElementById('temp-display').textContent = data.temperature + '℃';
    document.getElementById('condition-display').textContent = data.condition;
    document.getElementById('stat-temp').textContent = data.temperature + '℃';
    document.getElementById('stat-humidity').textContent = data.humidity + '%';
    document.getElementById('stat-source').textContent = data.source;
    document.getElementById('stat-sync').textContent = new Date().toLocaleTimeString();
    addLog('기상 데이터 동기화 성공 (source: ' + data.source + ')', 'ok');
  } catch (err) {
    addLog('기상 데이터 동기화 실패: ' + err, 'warn');
  }
}

function generateReport() {
  addLog('리포트 생성 요청 접수 (추후 백엔드 연동 예정)', 'ok');
}

syncWeather();
</script>
</body>
</html>
"""
