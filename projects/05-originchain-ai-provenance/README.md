[← 전체 프로젝트 목록](../../README.md)

# OriginChain — AI 콘텐츠 이력 검증 PoC

| 항목 | 내용 |
|---|---|
| **과목 / 구분** | 블록체인 · 팀 프로젝트(2조) · 2026.08 ~ 2026.09 |
| **핵심 산출물** | Solidity 허가형 레지스트리 컨트랙트 + 로컬 EVM(`eth-tester`) 검증 데모 |
| **기술 스택** | `Solidity (^0.8.20)` `Python` `web3.py` `py-solc-x` `eth-tester` `Pillow` |

---

## 문제 정의 및 아키텍처

AI 생성 이미지가 여러 편집 도구와 플랫폼을 거쳐 유통될 때 **C2PA 인증 상태가 플랫폼마다 다르게 표시되는 문제**를 완화하기 위해, 원본과 매니페스트는 오프체인에 두고 버전 관계·해시·상태 이력만 허가형 블록체인에 기록하는 레지스트리를 설계·구현했습니다.

```mermaid
flowchart LR
    GEN["Generator A (승인)"] -->|"registerContent(C001, V1, hash1)"| REG["OriginChainRegistry.sol"]
    EDIT["Editor B (승인)"] -->|"addRevision(C001, V2, hash2, prev=V1)"| REG
    UNAUTH["미승인 지갑"] -.->|"등록 시도 → 차단"| REG
    ADMIN["Admin"] -->|"changeStatus(Corrected / Revoked)"| REG
    REG -->|"getContent · verifyFileHash"| PX["Platform X"]
    REG -->|"동일 온체인 상태 조회"| PY["Platform Y"]
```

---

## 스마트 컨트랙트 인터페이스 (`OriginChainRegistry.sol`)

| 함수 | 권한 | 역할 |
|---|---|---|
| `authorizeIssuer` / `revokeIssuer` | `onlyAdmin` | 참여 사업자(생성·편집 발급자) 등록 및 권한 회수 |
| `registerContent(contentId, versionId, fileHash)` | `onlyAuthorizedIssuer` | 최초 생성본(V1) 등록 및 중복 파일 해시 차단 |
| `addRevision(contentId, versionId, fileHash, prev)` | `onlyAuthorizedIssuer` | 편집본(V2/V3) 등록 및 이전 버전 연결 |
| `changeStatus(contentId, versionId, status, note)` | `onlyAdmin` | 기존 기록 삭제 없이 `Active` → `Corrected` / `Revoked` 이력 누적 |
| `getContent` / `getVersions` / `getStatusHistory` | Public (`view`) | 플랫폼 공통 상태·버전 계보·변경 이력 조회 |
| `verifyFileHash` / `findByHash` | Public (`view`) | SHA-256 파일 해시 일치 검증 및 해시 기반 역조회 |

---

## 구성 및 실행

```text
├── OriginChainRegistry.sol   # Solidity 스마트 컨트랙트
├── demo.py                   # 로컬 EVM(eth-tester) 10단계 검증 시나리오
├── OriginChain_PoC.ipynb     # 단계별 실행 노트북
└── requirements.txt
```

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python demo.py
```
