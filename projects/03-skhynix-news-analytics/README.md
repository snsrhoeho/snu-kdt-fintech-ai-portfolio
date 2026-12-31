[← 전체 프로젝트 목록](../../README.md)

# SK하이닉스 뉴스·주가 변동 분석 대시보드

| 항목 | 내용 |
|---|---|
| **과목 / 구분** | 시각화 및 웹개발 · 개인 프로젝트 · 2026.08 |
| **원본 저장소** | [snsrhoeho/private](https://github.com/snsrhoeho/private) *(브랜치: `agent/sk-hynix-dashboard`)* |
| **핵심 기능** | 거래일 기준 뉴스 정렬, TF-IDF/PCA/KMeans·Spearman 탐색 분석, 오프라인 폴백, 데모 모드 |
| **기술 스택** | `Python` `FastAPI` `SQLite` `scikit-learn` `SciPy` `Kiwi / ChromaDB (선택)` `pytest` `Docker` `Cloudtype` |

---

## 주요 구현

SK하이닉스(`000660`) 일별 주가와 뉴스 제목·요약(snippet)을 거래일 기준으로 정렬해, 키워드·기사량·감성과 수익률 간의 **탐색적 상관관계**를 시각화하는 FastAPI 대시보드입니다.

- **거래일 정렬**: 장 마감(15:30 KST) 이후 및 주말 뉴스를 다음 거래일에 배정해 시점 누수 방지
- **탐색 분석**: TF-IDF · PCA · KMeans 토픽 군집화, 키워드 출현량과 lag 0/1/2 수익률의 Spearman 상관계수 · Bootstrap 95% 신뢰구간 · FDR 다중검정 보정 (40거래일 미만 시 표본 부족 경고)
- **오프라인 폴백**: `kiwipiepy` · `sentence-transformers` · `ChromaDB` 미설치 배포 환경에서도 TF-IDF·정규식 경로로 자동 전환
- **데이터 입력**: 키 없이 동작하는 합성 데모 모드(90거래일, 뉴스 100건+) 및 CSV 업로드 · NewsAPI · 한국투자증권(KIS) Open API 연동
- **보안·테스트**: KIS 토큰 서버 메모리 캐싱(응답·로그 미노출), `pytest` 단위 테스트 구성
