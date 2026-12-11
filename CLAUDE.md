# myAISky

실시간 기상 데이터 + AI 에이전트 모니터링을 보여주는 FastAPI 미니 대시보드.

## 구조
- `app.py` — FastAPI 백엔드. `/`(대시보드 HTML), `/api/weather`(JSON) 제공. `images/`를 StaticFiles로 마운트.
- `images/sky.jpg` — 대시보드 배경 이미지.
- `requirements.txt` — fastapi, uvicorn, requests, pydantic.

## 실행
```
pip install -r requirements.txt
uvicorn app:app --reload
```
브라우저에서 http://127.0.0.1:8000 접속.

## 날씨 데이터
`get_current_weather()`가 기상청(KMA) 초단기실황 API를 우선 시도하고, `KMA_API_KEY` 환경변수가 없거나 호출이 실패하면 mock 데이터로 폴백한다. 실제 키 연동 시 `KMA_NX`/`KMA_NY`(격자 좌표)도 환경변수로 맞춰야 한다.
