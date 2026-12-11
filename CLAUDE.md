# myAISky

실시간 기상 데이터 + AI 에이전트 모니터링을 보여주는 FastAPI 미니 대시보드.

## 구조
- `backend/main.py` — FastAPI 백엔드. `/`(대시보드 HTML), `/api/weather`(JSON), `/api/weather/logs`(저장된 기록 조회) 제공. `frontend/static/`을 `/static`으로 마운트.
- `backend/database.py` — SQLite(`backend/weather_logs.db`) 적재/조회. `weather_logs` 테이블(`id, temperature, condition, timestamp`)은 자동 생성됨.
- `frontend/templates/dashboard.html` — 대시보드 HTML/CSS/JS.
- `frontend/static/images/sky.jpg` — 대시보드 배경 이미지.
- `run.bat` — 루트에서 실행하면 `uvicorn backend.main:app --reload` 로 서버 기동.
- `requirements.txt` — fastapi, uvicorn, requests, pydantic, python-dotenv.

## 실행
```
pip install -r requirements.txt
run.bat
```
브라우저에서 http://127.0.0.1:8000 접속.

## 환경 변수 (.env)
`.env.example`을 복사해 `.env`로 만들고 값을 채운다. `.env`는 `.gitignore`에 포함되어 커밋되지 않는다.
- `KMA_SERVICE_KEY` — 공공데이터포털에서 발급받은 기상청 API 서비스키.
- `KMA_NX`/`KMA_NY` — 격자 좌표 (기본값: 서울 55/127).

## 날씨 데이터
`get_current_weather()`가 기상청(KMA) 초단기실황(getUltraSrtNcst) API를 우선 시도하고, `KMA_SERVICE_KEY`가 없거나 호출이 실패하면 mock 데이터로 폴백한다. 초단기실황은 매시 40분에 생성되므로, 40분 이전에는 직전 시각 데이터를 요청한다. `/api/weather` 호출마다 결과를 `weather_logs` 테이블에 자동 적재한다.
