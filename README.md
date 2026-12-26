# 뉴스 기사 관리 REST API

HICC 2026 동계방학 프로젝트 BE 개인과제

## 사용 기술
Python, FastAPI, SQLite

## 실행 방법 (Windows)
```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn main:app --port 8080
```
서버 주소: http://localhost:8080

## DB 초기화
첫 실행 때 articles.db와 테이블이 자동으로 만들어집니다.
처음부터 다시 시작하려면 서버를 끄고 articles.db를 삭제합니다.

## 테스트
서버를 켠 상태에서 실행합니다.
```
.venv\Scripts\python test_api.py
```

![테스트 결과](test_result.png)