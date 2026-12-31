# OriginChain — AI 생성 콘텐츠 이력 검증 블록체인 PoC

블록체인 · 팀 프로젝트(2조) · 2026.08 ~ 2026.09

AI 생성 이미지가 여러 편집 도구와 플랫폼을 거쳐 유통될 때 **C2PA 인증 상태가 플랫폼마다 다르게 표시되는 문제**를 완화하기 위해, 허가형 블록체인 레지스트리를 설계하고 로컬 EVM PoC를 구현한 프로젝트입니다.

---

## 문제와 설계

C2PA 매니페스트는 콘텐츠의 생성·편집 이력을 기록하지만, 이후 인증정보가 정정·철회되었을 때 각 플랫폼이 개별 DB만 보면 상태가 어긋날 수 있습니다. 반대로 한 사업자가 중앙 DB를 단독 운영하면 상태 변경과 처리 순서 결정권이 한곳에 몰립니다.

그래서 역할을 나누었습니다.
- **오프체인**: 원본 이미지, C2PA 매니페스트 원문
- **온체인(`OriginChainRegistry.sol`)**: 콘텐츠 ID, 버전 관계(`previousVersion`), SHA-256 파일 해시, 승인 발급자 권한, 상태 변경 이력(`Active` / `Corrected` / `Revoked`)

---

## 구현 내용 (`OriginChainRegistry.sol`, `demo.py`)

- **발급자 권한 제어**: `authorizeIssuer`, `revokeIssuer`로 승인된 사업자만 등록·개정 가능
- **최초 등록 및 버전 연결**: `registerContent`(V1 등록), `addRevision`(V2/V3를 이전 버전에 연결), 동일 파일 해시 중복 등록 차단 및 `findByHash` 역조회 지원
- **비파괴 상태 이력**: `changeStatus`, `getStatusHistory`로 기록을 지우지 않고 정정·철회 이력을 누적 보관
- **로컬 EVM PoC 시나리오**: `eth-tester` 환경에서 배포 → Generator A(V1) 등록 → Editor B(V2, `previousVersion=V1`) 연결 → 미승인 지갑 등록 차단 → 원본/변조 파일 해시 검증 → Platform X·Y 동일 조회 → `Corrected` 상태 이력 확인까지 전체 흐름 검증

---

## 실행 방법

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python demo.py
```

또는 `OriginChain_PoC.ipynb`와 `OriginChainRegistry.sol`을 같은 폴더에 두고 순서대로 실행하면 됩니다.

## 한계

- C2PA 매니페스트 발급·PKI 서명 검증과 다중서명 합의는 제외하고, 온체인 레지스트리의 핵심 등록·권한·상태 관리 동작을 확인하는 PoC 범위로 구현했습니다.
- 블록체인은 등록된 해시의 무결성과 상태 이력을 보존하지만, 최초 입력 내용 자체의 사실성이나 편집 여부를 자동으로 판별하지는 않습니다.

## 구성

```text
├── OriginChainRegistry.sol   # Solidity ^0.8.20 스마트 컨트랙트
├── demo.py                   # 로컬 EVM(eth-tester) 실행 스크립트
├── OriginChain_PoC.ipynb     # 단계별 PoC 노트북
└── requirements.txt
```
