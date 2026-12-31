# 05. OriginChain — AI 생성 콘텐츠 출처·버전 이력 검증 PoC

> **과목**: 블록체인 (2조 팀 프로젝트) · **시기**: 2026.08 ~ 2026.09  
> **상태**: Solidity 스마트 컨트랙트, Python 로컬 EVM 데모 및 PoC 노트북 수록

## 1. 문제 정의

C2PA(Coalition for Content Provenance and Authenticity) 표준은 AI 생성 콘텐츠의 출처와 편집 이력을 전자서명으로 기록하지만, 콘텐츠가 여러 생성 서비스·편집 도구·유통 플랫폼을 거치는 과정에서 다음과 같은 한계가 생깁니다.

- 인증정보가 정정·철회·대체되었을 때 플랫폼별로 반영 시점과 검증 결과가 달라질 수 있음
- 특정 사업자가 중앙 DB를 단독 운영할 경우 상태 변경 권한과 처리 순서 결정권이 한 기관에 집중됨

본 프로젝트는 **원본 이미지와 C2PA 매니페스트 원문은 오프체인에 두고**, 여러 참여기관이 공통으로 확인해야 하는 **콘텐츠 ID·버전 관계·SHA-256 파일 해시·발급자 권한·상태 변경 이력만 허가형 블록체인 레지스트리에 기록**하는 구조를 설계하고 최소 실행 PoC를 구현했습니다.

## 2. 스마트 컨트랙트 설계 (`OriginChainRegistry.sol`)

- **발급자 권한 관리**: `authorizeIssuer`, `revokeIssuer` (승인된 사업자만 콘텐츠 등록·버전 추가 가능)
- **최초 등록 및 파생 버전 연결**:
  - `registerContent(contentId, versionId, fileHash)`: 최초 생성본(`V1`) 등록
  - `addRevision(contentId, versionId, fileHash, previousVersion)`: 편집본(`V2`, `V3`…)을 이전 버전과 연결
  - 동일 파일 해시 중복 등록 방지 및 `findByHash(fileHash)` 역조회 인덱스 제공
- **비파괴 상태 이력 관리**: `changeStatus`, `getStatusHistory` — 기존 기록을 삭제하지 않고 `Active` → `Corrected` / `Revoked` 변경 이력(변경 주체·시각·사유)을 누적 보존
- **플랫폼 공통 조회 및 검증**: `getContent`, `getVersions`, `verifyFileHash`

## 3. PoC 검증 시나리오 (`demo.py` / `OriginChain_PoC.ipynb`)

외부 네트워크나 개인키 없이 로컬 테스트 EVM(`eth-tester`)에서 전체 흐름을 재현합니다.

1. Solidity `OriginChainRegistry.sol` 컴파일 및 로컬 EVM 배포
2. 관리자 계정이 `Generator A`, `Editor B`를 승인된 발급자로 등록
3. `Generator A`가 `V1.png` 생성 후 SHA-256 해시 등록
4. `Editor B`가 `V1`을 편집한 `V2.png`를 `previousVersion="V1"`로 연결 등록
5. 미승인 계정의 `V3` 등록 시도 → 스마트 컨트랙트 레벨에서 차단 확인
6. 원본 `V1` 해시 검증(`True`) vs. 변조 이미지 해시 검증(`False`) 확인
7. `Platform X`와 `Platform Y`가 동일 레지스트리에서 일치하는 `V2` 상태 조회 확인
8. `V2` 상태를 `Corrected`로 변경 후 삭제 없이 상태 이력이 보존되는지 확인

## 4. 로컬 실행 방법

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python demo.py
```

또는 `OriginChain_PoC.ipynb`와 `OriginChainRegistry.sol`을 같은 폴더(또는 Google Colab 작업 공간)에 두고 순차 실행할 수 있습니다.

## 5. 설계 범위 및 한계

- 본 PoC는 C2PA 매니페스트 발급/PKI 서명 검증과 M-of-N 다중서명 합의를 제외한 **온체인 레지스트리 핵심 로직 검증**에 집중했습니다.
- 블록체인은 등록된 해시의 무결성과 상태 이력을 보존하지만, 최초 입력 시점의 사실성이나 파일의 편집 여부를 자동으로 판별하지는 않습니다(승인된 발급자의 선언을 전제로 함).

## 6. 수록 파일

```text
05-originchain-ai-provenance/
├── OriginChainRegistry.sol   # Solidity ^0.8.20 스마트 컨트랙트
├── demo.py                   # 로컬 EVM(eth-tester) 기반 전체 시나리오 실행 스크립트
├── OriginChain_PoC.ipynb     # 단계별 설명 및 실행 노트북
└── requirements.txt          # web3, py-solc-x, eth-tester, Pillow
```
