# SK하이닉스 뉴스·주가 변동 분석 대시보드

시각화 및 웹개발 · 개인 프로젝트 · 2026.08 · [전체 코드 보기](https://github.com/snsrhoeho/private) *(브랜치: `agent/sk-hynix-dashboard`)*

SK하이닉스(`000660`) 일별 주가와 뉴스 제목·요약(snippet)을 거래일 기준으로 맞춰, 뉴스 키워드·기사량·감성과 수익률 간의 **탐색적 상관관계**를 시각화하는 FastAPI 대시보드입니다.

---

## 핵심 구현

- **거래일 기준 정렬**: 정규장 마감(15:30 KST) 이후와 주말 뉴스를 다음 실제 거래일에 배정해 시점 누수 방지
- **탐색 분석 파이프라인**: TF-IDF · PCA · KMeans 토픽 군집화, 거래일별 키워드 출현량과 lag 0/1/2 수익률의 Spearman 상관계수 · Bootstrap 95% 신뢰구간 · FDR 다중검정 보정 계산 (40거래일 미만 시 표본 부족 경고)
- **오프라인 폴백 구조**: 로컬에서는 `kiwipiepy` · `sentence-transformers` · `ChromaDB`를 활용하되, 경량 배포 환경(`requirements.cloudtype.txt`)에서는 앱 중단 없이 TF-IDF·정규식 경로로 자동 전환
- **데모 모드 & API 연동**: 키 없이도 90거래일·100건 이상 합성 데모 데이터로 바로 실행 가능하며, CSV 업로드 및 NewsAPI·한국투자증권(KIS) Open API 연동 지원
- **보안과 테스트**: KIS 토큰은 서버 메모리에서만 만료 전까지 캐시해 외부 노출을 막고, `pytest`로 뉴스 정렬·API 모킹·분석·헬스체크 테스트 구성

## 사용 기술

`Python` · `FastAPI` · `SQLite` · `scikit-learn` · `SciPy` · `Kiwi / ChromaDB (선택)` · `pytest` · `Docker` · `Cloudtype`

## 한계와 메모

- 뉴스와 주가 변동 간 탐색적 상관관계를 확인하는 분석 대시보드이며, 인과관계 주장이나 투자 판단 자료가 아닙니다.
