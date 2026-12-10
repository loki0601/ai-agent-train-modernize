# CLAUDE.md — bakerydemo 현대화 프로젝트 규칙

## 1. 프로젝트 목표
- **원본 기준선**: `bakerydemo` (`64a1021`, 2022-04-11) — Python `3.10.22` / Django `4.0.10` / Wagtail `2.16.3`
- **현대화 목표**: Python `3.12` / Django `6` / Wagtail `8.1`로 업그레이드
- **보존 대상**:
  - 기존 사용자 기능 전반(홈, 블로그, 빵, 매장 위치, 갤러리, 소개, 문의 폼, 검색)
  - Wagtail v2 API 계약(`/api/v2/pages/`, `/api/v2/images/`)
  - 기존 SQLite DB(`bakerydemodb`) 데이터 무결성(**총 31개 페이지**, **37개 이미지**)

## 2. 런타임 및 실행 명령 규칙
- **기본(타깃) 현대화 환경**: `.venv312/bin/python` (Python 3.12.16 / Django 6.0 / Wagtail 8.1)
  - 로컬 도구 체인 `../.tools/python/cpython-3.12.16-*` 인터프리터로 생성되었다.
  - 모든 기본 점검·테스트·매핑 검증은 `.venv312/bin/python`으로 실행한다:
    - `.venv312/bin/python manage.py check`
    - `.venv312/bin/python manage.py test tests --verbosity=2`
    - `.venv312/bin/python harness/check_mapping.py`
- **원본 기준선 환경 (읽기 전용, 수정 금지)**: `.venv/bin/python` (Python 3.10.22 / Django 4.0.10 / Wagtail 2.16.3)
  - 패키지 추가·업그레이드·삭제 금지. 원본 기준선 대조 용도로만 보존한다.

## 3. 프로젝트 공통 규약 (Project Common Conventions)

### 3.1 식별자(ID) 규칙
- **Feature ID**: `F-{DOMAIN}-{NNN}`
  - `{DOMAIN}`은 대문자 도메인 약어 사전만 허용한다:
    `NAV`, `BLOG`, `BREAD`, `LOC`, `PAGE`, `SEARCH`, `FORM`, `API`, `DATA`
  - `{NNN}`은 3자리 0-패딩 숫자(`001`~`999`)
  - 예: `F-NAV-001`, `F-API-001`, `F-DATA-001`
- **Test ID**: `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}`
  - `{DOMAIN}-{NNN}`은 대응하는 Feature ID의 도메인·번호와 일치한다.
  - `{TYPE}`은 다음 4가지만 허용한다: `FUNC` (기능), `INT` (통합), `REG` (회귀), `PERF` (성능)
  - 마지막 `{NNN}`은 3자리 0-패딩 순번(`001`~`999`)
  - 예: `T-API-001-INT-001`, `T-DATA-001-REG-001`

### 3.2 식별자 불변성 (Immutability)
- 모든 Feature ID와 Test ID는 저장소 전체에서 **유일(unique)**해야 한다.
- 리팩터링, 파일 이동, 클래스/함수 이름 변경 시에도 기존 ID를 **그대로 유지**한다.
- 삭제된 기능이나 테스트의 ID는 **절대 재사용하지 않는다**.

### 3.3 다대다 매핑 및 자동 검증
- Feature ID ↔ 소스 파일(`bakerydemo/**`) ↔ Test ID(`tests/**`) 간의 다대다(N:M) 추적 매핑은 `harness/mapping.json`에 기록한다.
- `harness/check_mapping.py`를 실행해 다음을 자동 검증한다:
  - ID 중복 여부
  - `F-{DOMAIN}-{NNN}` / `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}` 형식 및 도메인/타입 사전 위반 여부
  - 존재하지 않는 소스 파일 또는 테스트 심볼/파일 등 누락·깨진 참조 여부

## 4. 테스트 표준화 규칙
- **Given–When–Then 구조**: 모든 테스트는 사전 조건(Given), 실행(When), 검증(Then) 흐름이 명확히 드러나도록 작성한다.
- **외부 관찰 가능 동작 중심**: 내부 구현 세부 사항(프라이빗 메서드, 내부 ORM 쿼리 구조 등)이 아니라 HTTP 상태 코드, HTML 핵심 콘텐츠, JSON 응답 스키마/값, DB 레코드 결과 등 **외부에서 관찰 가능한 동작과 출력**만 검증한다.
- **공통 Fixture / Factory / Parameterized Testing**:
  - 중복 데이터를 줄이기 위해 공통 픽스처·팩토리 헬퍼를 사용한다.
  - 유사한 URL/입력 케이스는 `unittest.TestCase.subTest` 기반 파라미터화 테스트로 구조화한다.
- **실행 전략**:
  - 작업 중 국소 변경 시에는 `git diff`와 `harness/mapping.json`을 기준으로 영향받는 테스트만 선택 실행한다.
  - 단계 마감 및 최종 병합 전에는 **전체 회귀 테스트 스위트**를 실행해 전량 통과를 확인한다.

## 5. 문서화·리뷰·보호 규칙
- **표준 문서 위치**:
  - 단일 기능 체크리스트: `notes/FEATURE_CHECKLIST.md`
  - 로드맵 및 누적 단계 리뷰: `notes/ROADMAP.md`
  - 설계·업그레이드 의사결정 기록: `notes/decisions.md`
  - 최종 전후 비교 리포트: `notes/report.md`
- **테스트 동결 규칙**:
  - `baseline-modernize` 태그가 생성된 이후에는 실패하는 테스트를 통과시키기 위해 `tests/` 또는 `tests/expected/`를 수정하지 않는다.
  - 실패 원인은 애플리케이션 코드·설정·마이그레이션 호환성 수정으로 해결한다.
- **보고 규칙**:
  - 모든 설명, 의사결정, 리뷰 및 리포트는 **한국어**로 작성한다.
  - 성공/실패 판단은 추측이 아니라 **실제 실행한 명령어와 출력 증거**를 함께 기재한다.
