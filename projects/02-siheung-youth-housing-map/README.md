[← 전체 프로젝트 목록](../../README.md)

# 나혼자산다 in 시흥

| 항목 | 내용 |
|---|---|
| **과목 / 구분** | 시각화 및 웹개발 · 팀 프로젝트(2조) · 2026.08 |
| **원본 저장소** | [snsrhoeho/SNU_-visualization](https://github.com/snsrhoeho/SNU_-visualization) |
| **담당 영역** | 데이터 수집·정제 파이프라인, FastAPI 백엔드, 지도·러닝코스·챗봇 UI 통합, Docker/Cloudtype 배포 |
| **기술 스택** | `Python` `FastAPI` `Uvicorn` `HTML/CSS/JS` `Naver Maps API` `GeoJSON` `Docker` `Cloudtype` |

---

## 시스템 구조

시흥시 거주·자취 후보 동네를 비교하기 위해 **생활 인프라 충족도, 법정동별 전월세 실거래가, 청년 공공임대 공급, 러닝코스, AI 도우미**를 통합한 FastAPI 웹 서비스입니다.

```mermaid
flowchart LR
    RAW["공공데이터포털 실거래가 · 시흥 생활인프라 CSV · 경계 데이터"] --> ETL["로컬 수집·정제 스크립트 (scripts/)"]
    ETL --> PROC["읽기 전용 정제 JSON · GeoJSON (data/processed/)"]
    PROC --> API["FastAPI 서버 (app/main.py · Docker / Cloudtype)"]
    API --> UI1["동네 조건 추천 · 충족도 지도 (Naver Maps + SVG)"]
    API --> UI2["법정동 전월세 · 공공임대 비교 리포트"]
    API --> UI3["주소 반경 분석 · 보행 동선 러닝코스 · AI 도우미"]
```

---

## 주요 기능 및 담당 구현

- **데이터 수집·정제 (`scripts/`)**
  - 국토교통부 전월세 실거래가 수집 및 환산월세 계산(`월세 + 보증금 × 연 전환율 ÷ 12`, 전환율 4/5/6%)
  - 시흥시 생활 인프라(공원, 병원·약국, 마트·편의점, CCTV·보안등, 체육·반려동물 시설 등) CSV 정제 및 법정동·행정동 경계 GeoJSON 구축
- **백엔드 API (`app/main.py`)**
  - `/api/dashboard`, `/api/infrastructure`, `/api/legal-dong-rent`, `/api/housing-costs`
  - `/api/geocode`, `/api/nearby-facilities`, `/api/transport`, `/api/chat` 및 세션 인증 구현
- **지도·UI 통합 (`static/`)**
  - 생활 조건 선택 → 동네 충족도 지도 → 최대 2곳 나란히 비교 리포트 흐름 구현
  - 실제 보행 동선 기반 러닝코스 지도·애니메이션·상세 팝업, 문맥 기반 AI 도우미 연결
- **배포 구성**: 무료 티어 임시 디스크 초기화에 대비해 읽기 전용 정제 JSON만 서빙하는 Docker / Cloudtype 구성
