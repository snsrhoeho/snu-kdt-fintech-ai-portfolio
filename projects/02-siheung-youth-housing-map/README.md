[← 전체 프로젝트 목록](../../README.md)

# 나혼자산다 in 시흥

| 항목 | 내용 |
|---|---|
| **과목 / 구분** | 시각화 및 웹개발 · 팀 프로젝트(2조) · 2026.08 |
| **원본 저장소** | [snsrhoeho/SNU_-visualization](https://github.com/snsrhoeho/SNU_-visualization) |
| **담당 영역** | 데이터 수집·정제 파이프라인, FastAPI 백엔드, 지도·러닝코스·챗봇 UI 통합, Docker/Cloudtype 배포 |
| **기술 스택** | `Python` `FastAPI` `Uvicorn` `HTML/CSS/JS` `Naver Maps API` `GeoJSON` `Docker` `Cloudtype` |

---

## 주요 기능

시흥시 거주·자취 후보 동네를 비교하기 위해 **생활 인프라 충족도, 법정동별 전월세 실거래가, 청년 공공임대 공급, 러닝코스, AI 도우미**를 통합한 FastAPI 웹 서비스입니다.

- **생활 조건 기반 동네 추천**: 카페·병원·공원·편의점·안전시설 등 조건 선택 → 동네별 충족도 지도(Naver Maps + SVG) 시각화 및 최대 2곳 비교
- **전월세·공공임대 비교**: 소형 민간 임대주택(전용 20~39㎡) 환산월세(`월세 + 보증금 × 연 전환율 ÷ 12`, 전환율 4/5/6%)와 청년 공공임대 공급 비교
- **주소 주변 분석 & 러닝코스**: 주소 검색 기준 반경 내 시설·교통 조회, 실제 보행 동선 기반 러닝코스 지도·애니메이션·상세 팝업 제공
- **AI 도우미**: 현재 조회 중인 동네·조건 문맥을 반영한 질의응답 챗봇

---

## 담당 구현

- **데이터 수집·정제 (`scripts/`)**: 국토교통부 전월세 실거래가 수집, 시흥시 생활 인프라 CSV 통합, 법정동·행정동 경계 GeoJSON 구축
- **백엔드 API (`app/main.py`)**: `/api/dashboard`, `/api/infrastructure`, `/api/legal-dong-rent`, `/api/geocode`, `/api/nearby-facilities`, `/api/transport`, `/api/chat` 구현
- **지도·UI 통합 (`static/`)**: 동네 추천·비교 리포트, 러닝코스 보행 동선 지도, AI 도우미 화면 및 세션 인증 연결
- **배포**: 정제 JSON(`data/processed/`) 읽기 전용 서빙 구조의 Docker / Cloudtype 구성
