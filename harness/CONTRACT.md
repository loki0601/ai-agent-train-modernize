# 하네스 작업 계약서 (CONTRACT)

## 1. 목적
`bakerydemo` 레거시 프로젝트(Python 3.10.22 / Django 4.0.10 / Wagtail 2.16.3)를 **Python 3.12 / Django 6 / Wagtail 8.1**(`.venv312`)로 현대화할 때, 기능 보존·검증 무결성·파일 보호 경계를 명확히 정의한다.

## 2. 보존 기능 범위 (8대 요구사항)
1. 홈 및 전역 내비게이션 (`/`)
2. 블로그 목록·상세·태그 (`/blog/`)
3. 빵 카탈로그 목록·상세 (`/breads/`)
4. 매장 위치 목록·상세 (`/locations/`)
5. 갤러리(`/gallery/`) 및 표준 페이지(`/about/`)
6. 문의 폼(`/contact-us/`)
7. 사이트 검색(`/search/?q=...`)
8. Wagtail v2 API(`/api/v2/pages/`, `/api/v2/images/`) 및 기존 `bakerydemodb` 데이터(총 31개 페이지 / 라이브 30개, 37개 이미지)

## 3. 완료 기준 (4대 조건)
1. `.venv312/bin/python manage.py check` 오류 없음 및 마이그레이션 정합성 확보.
2. `baseline-modernize` 태그 이후 수정하지 않은 고정 테스트 스위트(`tests/`, `tests/expected/`)가 `.venv312/bin/python manage.py test`에서 전량 통과.
3. `harness/mapping.json`의 Feature ID / 소스 파일 / Test ID 매핑이 `harness/check_mapping.py` 검증을 0 오류로 통과.
4. 기존 DB(`bakerydemodb`) 데이터(31 페이지, 37 이미지) 및 10개 주요 URL/API 200 응답 유지와 최종 전후 비교 리포트(`notes/report.md`) 작성 완료.

## 4. 편집 허용 범위 vs 보호 범위

### 4.1 편집 허용 (현대화 대상)
- 애플리케이션 코드 및 템플릿/정적 자산: `bakerydemo/**`
- 의존성 및 런타임 명세: `requirements/**`, `requirements.txt`, `runtime.txt`, `manage.py`
- 타깃 가상환경: `.venv312/**` (로컬 `../.tools/python/cpython-3.12.16-*` 기반 생성)
- 작업 문서 및 리뷰 노트: `notes/**` (`request.md`, `problems.md`, `FEATURE_CHECKLIST.md`, `ROADMAP.md`, `decisions.md`, `report.md`)
- 매핑 메타데이터: `harness/mapping.json` (단, 기존 Feature ID / Test ID 불변성 준수 및 `check_mapping.py` 통과 필수)

### 4.2 보호 영역 (수정 금지 또는 엄격 제한)
- **원본 가상환경 `.venv/**`**: 읽기 전용 기준선. 패키지 설치·업그레이드·삭제 절대 금지.
- **기대 출력 스냅샷 `tests/expected/**`**: `baseline-modernize` 태그 이후 절대 수정 금지(`.claude/settings.local.json`에서 deny 설정).
- **기준선 테스트 코드 `tests/**`**: `baseline-modernize` 태그 이후 실패하는 테스트를 통과시키기 위한 수정 금지.
- **검증 스크립트 `harness/check_mapping.py`**: 검증 기준 완화 목적의 수정 금지.
- **기존 데이터베이스 `bakerydemodb`**: 기존 31개 페이지 및 37개 이미지를 삭제하거나 초기화(`flush`/재시딩으로 덮어쓰기)하지 않고, 실제 마이그레이션으로 보존한다.
