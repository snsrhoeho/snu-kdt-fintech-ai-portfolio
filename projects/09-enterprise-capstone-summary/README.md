[← 전체 프로젝트 목록](../../README.md)

# 기업 캡스톤 — 콘텐츠 기획 지원 데스크톱 앱

> 기업 비공개 과제로 기업명·IP명·소스코드·내부 데이터는 제외하고, 아키텍처와 담당 기술 과제 중심으로 정리한 문서입니다.

| 항목 | 내용 |
|---|---|
| **구분 / 기간** | 서울대학교 KDT 13기 기업 연계 캡스톤 (팀) · 2026.11 ~ 진행 중 |
| **담당 영역** | Windows 데스크톱 앱 셸, 로컬 엔진·UI 통합, 서명 패키징·업데이트, 콘티·PPTX 검증, 자동 테스트 |
| **대상 환경** | Windows 10/11 (x64, WebView2), Python 3.11 |
| **주요 기술** | `Python 3.11` `Windows WebView2` `PyInstaller` `pip --require-hashes` `HTML/CSS/JS` `PPTX` `PNG IPTC` `pytest` `node --test` |

---

## 1. 프로젝트 개요

캐릭터 IP 콘텐츠 기획 실무에서 반복되는 외부 트렌드 탐색, 과거 기획안 검색, 콘티 초안 작성, 시안 이미지 확인, 발표 자료(PPTX) 정리를 하나의 흐름으로 묶는 **Windows PC 설치형 데스크톱 애플리케이션**입니다. 사내 보안 정책과 오프라인 환경을 고려해 로컬 엔진·서명된 자료 묶음 기반으로 설계했습니다.

---

## 2. 시스템 아키텍처

```mermaid
flowchart TB
    subgraph PC["사용자 Windows PC"]
        SHELL["데스크톱 앱 셸 (WebView2)"]
        ENGINE["로컬 기획 엔진 (Python · 127.0.0.1)"]
        UI["콘티·기획안 편집 UI (판 비교 · 3안 비교 · PPTX 점검)"]
        PACK["서명된 자료 묶음 (.pack) · 주간 트렌드 (.json + .sig)"]
        POLICY["서명된 PC 정책 · 진단 문제 보고서"]
    end

    subgraph EXT["외부 / 개발 연동"]
        UPD["업데이트 폴더 (패치 · 팩 · 트렌드)"]
        WORKER["원격 이미지 생성 워커 (개발 시 --mock-worker)"]
    end

    SHELL <-->|"시작·종료 생명주기 제어"| ENGINE
    SHELL --- UI
    UI <-->|"로컬 HTTP"| ENGINE
    ENGINE --> PACK
    ENGINE --> POLICY
    UPD -.->|"전자서명 검증 후 반영"| PACK
    ENGINE <-->|"진행·잔여 시간 추정 / PNG IPTC 기록"| WORKER
```

<details>
<summary>상세 작업 흐름 보기 (콘티 편집 → 시안 생성 → PPTX 점검 · 승인본 저장)</summary>

```mermaid
sequenceDiagram
    actor User as 기획 담당자
    participant UI as 편집 UI (WebView2)
    participant Engine as 로컬 기획 엔진
    participant Worker as 이미지 워커 (원격 / Mock)

    User->>UI: 콘티 작성 · 컷 단일 AI 재작성 요청
    UI->>Engine: 임시 저장 · 판 이력 보관 (Diff 비교 / 되돌리기)
    User->>UI: 시안 이미지 생성 요청
    UI->>Engine: 작업 큐 등록 (경과·잔여 시간 추정)
    Engine->>Worker: 이미지 생성 요청
    Worker-->>Engine: PNG 반환
    Engine->>Engine: PNG IPTC 디지털 출처 기록 · 판 번호 태깅
    Engine-->>UI: 시안 미리보기 반영
    User->>UI: PPTX 내보내기 요청
    UI->>Engine: 슬라이드 사전 점검 (넘침 · 빈칸 · 작은 글자)
    Engine-->>UI: 점검 결과 · 미리보기 및 발표자 노트(초안·근거) 포함 저장
    Engine->>Engine: AI 생성 표시본 · 검토 사본 대조 저장
```

</details>

---

## 3. 핵심 기술 과제와 해결

### 1) 사내 PC 환경의 안전한 설치·업데이트·데이터 격리
- **과제**: 일반 실무자 PC에 Python·의존성을 직접 설치하기 어렵고, 외부 서버 상시 연결이나 미검증 패키지 반입을 차단해야 함
- **해결**:
  - `pip --require-hashes` 해시 잠금 의존성(`requirements/*.lock.txt`)과 `PyInstaller` 빌드·설치 패키징 구성
  - WebView2 창과 로컬 엔진의 시작·정상 종료·일별 로그 기록 생명주기를 앱 셸에서 일괄 제어하고, 개발 플래그(`--dev`, `--debug`, `--mock-worker`)는 배포 빌드에서 거부
  - 업데이트 폴더의 신규 판, 서명된 PC 정책, 자료 묶음(`.pack`), 주간 트렌드(`.json` + `.sig`)를 검증 후 적용하고 직전 주 정식 트렌드 사본을 자동 보관해 주간 변화 비교 지원

### 2) 엔진·UI 멀티 저장소 통합 시 이력 유실·충돌 방지
- **과제**: 팀 내 엔진 저장소와 화면 저장소를 데스크톱 앱 저장소로 반복 반영할 때 수동 복사 누락이나 의도치 않은 삭제 위험 발생
- **해결**:
  - 원본 저장소를 읽기 전용으로 두고 임시 `git worktree`와 허용 목록 검사를 거쳐 vendor 브랜치에 바이트 단위로 커밋한 뒤 `--no-ff` 병합하는 자동 가져오기 도구 구현
  - 가져온 모든 파일의 원본 경로·SHA-256·날짜를 `vendor/IMPORTED_FROM.json`에 기록하고, 출처에 없는 파일 삭제나 브랜치 오염 감지 시 자동 롤백

### 3) 콘티 수정·PPTX 산출물 품질 검증 및 생성물 출처 표시
- **과제**: 기획안 다회 수정 시 버전 추적이 어렵고, 내보낸 PPTX의 텍스트 넘침·빈칸 오류와 AI 시안 이미지의 출처 표시 누락을 사전에 막아야 함
- **해결**:
  - 단일 컷 AI 재작성, 편집 중 임시 저장, 첫 판 보관, **판 비교(변경 글자 표시)·되돌리기**, 3개 기획안 나란히 보기 구현
  - PPTX 저장 전 **슬라이드 미리보기 및 넘침·빈칸·작은 글자 자동 점검**, 판 번호 파일명 및 발표자 노트(초안·근거) 삽입
  - 생성된 PNG에 **IPTC 디지털 출처 메타데이터**를 기록하고, AI 생성 표시본과 검토 사본을 대조 저장
  - 원격 이미지 워커의 경과·잔여 시간 추정과 원인별 멈춤·오류 안내 구현

### 4) 기업 비공개 데이터 반입 없는 테스트·진단 체계
- **과제**: 실제 기업 자료를 개발 저장소에 넣지 않고도 엔진·패키징·UI·승인본 품질을 회귀 검증하고, 현장 오류를 안전하게 수집해야 함
- **해결**:
  - 합성 픽스처 데이터와 `--mock-worker`만으로 `pytest`(엔진·팩·셸·도구·승인본 자동 점검) 및 `node --test`(UI 테스트) 스위트 운영
  - 정책·자료 묶음·트렌드 상태와 허용된 로그·오류 코드만 필터링해 저장하는 진단용 문제 보고서 내보내기 구현

---

## 4. 보안·품질 검증 매트릭스

| 영역 | 적용 메커니즘 | 검증 방법 |
|---|---|---|
| 의존성 무결성 | `requirements/*.lock.txt` 해시 잠금 설치 | `pip install --require-hashes` |
| 배포·자료 신뢰성 | 전자서명(`.sig`) 검증 및 배포 빌드 개발 플래그 차단 | 정책·팩·트렌드 검증 테스트 (`pytest`) |
| 멀티 레포 병합 | 읽기 전용 `git worktree` + `vendor/IMPORTED_FROM.json` (SHA-256) | `tests/tools` 자동 회귀 테스트 |
| 산출물 품질 | PPTX 넘침·빈칸·작은 글자 사전 점검, PNG IPTC 출처 기록 | 승인본 자동 점검 테스트 + `node --test` |
| 데이터 격리 | 개발 저장소에 실데이터 미반입, 합성 픽스처·Mock Worker 사용 | 오프라인 전체 테스트 스위트 실행 |
