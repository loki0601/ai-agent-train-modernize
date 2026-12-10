# 현대화 업그레이드 로드맵 (ROADMAP)

## 1. 맥락 및 근본 과제
- **원본 기준선**: `bakerydemo` (`64a1021`, 2022-04-11) — Python `3.10.22` / Django `4.0.10` / Wagtail `2.16.3`
- **기준선 동결 태그**: `baseline-modernize` (커밋 `d6d69bc`, 9개 기능 · 17개 테스트 전량 통과 및 `harness/mapping.json` 검증 완료)
- **근본 과제**: Wagtail 2.16 → 8.1(메이저 6단계) 및 Django 4.0 → 6.0(메이저 2단계) 도약 과정에서 발생하는 `wagtail.core` 제거, `edit_handlers` 통합, `modeladmin` 제거, `wagtailfontawesome` 비호환, `Query` 모델 이동, 설정 키 제거, 픽스처·DB 스키마 변동을 해결하면서도 **기존 사용자 기능·API v2·DB 데이터(페이지 31건, 이미지 37건)**를 100% 보존해야 한다.

## 2. 최상위 목표 및 완료 기준
1. `.venv312/bin/python` (Python 3.12.16 / Django 6.0 / Wagtail 8.1)에서 `manage.py check` 오류 0건 및 마이그레이션 정합성 확보.
2. `baseline-modernize` 이후 **단 한 줄도 수정하지 않은** `tests/` 및 `tests/expected/` 스위트 17/17 전량 통과.
3. `harness/check_mapping.py` 검증 0 오류 통과 (`9 features, 17 tests validated`).
4. 기존 SQLite DB(`bakerydemodb`) 마이그레이션 후 페이지 31건(라이브 30건)·이미지 37건·10개 주요 URL/API 200 응답 보존 및 전후 비교 리포트(`notes/report.md`)·의사결정서(`notes/decisions.md`) 완성.

## 3. 작업 범위 경계
- **편집 허용**: `.venv312/**`, `requirements/**`, `runtime.txt`, `bakerydemo/**` (코드·설정·템플릿·픽스처·마이그레이션), `bakerydemodb` (실제 마이그레이션 적용), `notes/**`, `harness/mapping.json` (신규 파일 추가 시에만, 기존 ID 불변).
- **보호 (수정 금지)**: `.venv/**` (읽기 전용 기준선), `tests/**` 및 `tests/expected/**` (`baseline-modernize` 이후 동결), `harness/check_mapping.py` (검증 완화 금지).

---

## 4. 단계별 업그레이드 계획 (3 Phases)

### Phase A — 런타임 · 의존성 · 핵심 코드 업그레이드
- **목적**: 타깃 가상환경(`.venv312`)을 구축하고 Django 6.0 / Wagtail 8.1과 충돌하는 의존성·설정·임포트·패널·훅·템플릿·기존 마이그레이션을 일괄 현대화해 `manage.py check`가 통과하는 코드 상태를 만든다.
- **사전 조건**: `baseline-modernize` 태그 완료, 로컬 파이썬 `../.tools/python/cpython-3.12.16-*` 존재, `.venv` 미수정 상태.
- **대상 항목 (`notes/gap.md`)**: `G-01`, `G-02`, `G-03`, `G-04`, `G-05`, `G-06`, `G-08`(런타임·의존성 부분)
- **파일 범위**:
  - `.venv312/**` (신규 생성), `requirements/base.txt`, `runtime.txt`
  - `bakerydemo/settings/base.py`, `bakerydemo/settings/dev.py`, `bakerydemo/settings/production.py`, `bakerydemo/urls.py`
  - `bakerydemo/base/models.py`, `bakerydemo/base/blocks.py`, `bakerydemo/base/wagtail_hooks.py`, `bakerydemo/base/templatetags/navigation_tags.py`, `bakerydemo/base/management/commands/load_initial_data.py`
  - `bakerydemo/blog/models.py`, `bakerydemo/breads/models.py`, `bakerydemo/locations/models.py`, `bakerydemo/search/views.py`
  - `bakerydemo/templates/includes/head.html`
  - `bakerydemo/{base,blog,breads,locations}/migrations/*.py` (구 `wagtail.core` 임포트 정리)
- **구체 실행 절차**:
  1. `../.tools/python/cpython-3.12.16-macos-aarch64-none/bin/python3 -m venv .venv312` 생성.
  2. `requirements/base.txt` 및 `runtime.txt`를 Python 3.12 / Django 6.0 / Wagtail 8.1 기준으로 갱신하고 `.venv312/bin/pip install -r requirements.txt` 설치.
  3. `settings/`에서 `wagtail.core` → `wagtail`, `modeladmin`·`wagtailfontawesome`·`USE_L10N` 제거, `BASE_URL` → `WAGTAILADMIN_BASE_URL` 반영.
  4. 앱 코드·`urls.py`·`templatetags/`·`load_initial_data.py`·`search/views.py`의 `wagtail.core.*`, `edit_handlers`, `Query` 임포트 및 패널 교체.
  5. `wagtail_hooks.py`를 `SnippetViewSet`/`SnippetViewSetGroup`으로 전환하고 모델 클래스의 중복 `@register_snippet` 제거.
  6. `head.html`에서 `wagtailfontawesome` 태그 제거 및 기존 `migrations/*.py`의 `wagtail.core` 참조를 `wagtail`로 치환.
  7. `.venv312/bin/python manage.py check` 실행 및 경고/오류 해소.
- **기대 산출물**: Python 3.12.16 / Django 6.0 / Wagtail 8.1 환경에서 `manage.py check` 오류 0건 통과.
- **참조 Feature ID / Test ID**:
  - Feature: `F-NAV-001`, `F-BLOG-001`, `F-BREAD-001`, `F-LOC-001`, `F-PAGE-001`, `F-SEARCH-001`, `F-FORM-001`, `F-API-001`, `F-DATA-001` (전 도메인 공통 코드 변경)
  - Test: Phase A 말미 `manage.py check` 확인 후 Phase B에서 전량 검증 (`T-*-001` 17건)
- **매핑·영향 범위 검증 명령**:
  ```bash
  .venv312/bin/python harness/check_mapping.py --diff baseline-modernize
  ```
- **종료 기준 (Exit Criteria)**:
  - `.venv312/bin/python -c "import sys, django, wagtail; ..."`에서 Python 3.12 / Django 6.0 / Wagtail 8.1 확인
  - `.venv312/bin/python manage.py check` 종료 코드 `0` (`System check identified no issues`)
  - `git diff baseline-modernize -- tests/` 출력 0줄

---

### Phase B — 픽스처 · 신규 마이그레이션 · 실제 DB 업그레이드 및 전체 회귀 검증
- **목적**: 초기 픽스처(`bakerydemo.json`)와 신규 마이그레이션을 Wagtail 8.1 스키마에 맞추고, 실제 `bakerydemodb`를 무손실 마이그레이션한 뒤 동결된 17개 기준선 테스트를 전량 통과시킨다.
- **사전 조건**: Phase A 완료 및 `manage.py check` 통과.
- **대상 항목 (`notes/gap.md`)**: `G-07`, `G-08`(픽스처·마이그레이션·DB 업그레이드 부분)
- **파일 범위**:
  - `bakerydemo/base/fixtures/bakerydemo.json`
  - `bakerydemo/base/migrations/0007_*.py`, `bakerydemo/blog/migrations/0004_*.py` 등 신규 마이그레이션 파일
  - `bakerydemodb` (실제 SQLite DB 마이그레이션 적용 — 사전에 백업 없이 초기화/삭제 금지)
- **구체 실행 절차**:
  1. `bakerydemo/base/fixtures/bakerydemo.json` 보정: `wagtailsearch.query`/`querydailyhits` → `wagtailsearchpromotions.*`, 구 `wagtailcore.grouppagepermission` 정리, 모든 `wagtailcore.page`에 `"locale": 1` 부여.
  2. `.venv312/bin/python manage.py makemigrations --check --dry-run` 확인 후 필요한 신규 마이그레이션 생성(`makemigrations`).
  3. `.venv312/bin/python manage.py migrate` 및 `.venv312/bin/python manage.py update_index`를 실제 `bakerydemodb`에 적용.
  4. 실제 `bakerydemodb`에서 페이지 31건(라이브 30건)·이미지 37건 및 10개 주요 URL/API 200 응답을 직접 프로브해 무손실 확인.
  5. `.venv312/bin/python manage.py test tests --verbosity=2` 실행해 동결된 17개 테스트 전량 통과 확인.
- **기대 산출물**: 무손실 업그레이드된 `bakerydemodb` + 17/17 전체 회귀 테스트 통과.
- **참조 Feature ID / Test ID**:
  - Feature: `F-NAV-001`, `F-BLOG-001`, `F-BREAD-001`, `F-LOC-001`, `F-PAGE-001`, `F-SEARCH-001`, `F-FORM-001`, `F-API-001`, `F-DATA-001`
  - Test: `T-NAV-001-FUNC-001`, `T-NAV-001-REG-001`, `T-BLOG-001-FUNC-001`, `T-BLOG-001-REG-001`, `T-BREAD-001-FUNC-001`, `T-BREAD-001-REG-001`, `T-LOC-001-FUNC-001`, `T-LOC-001-REG-001`, `T-PAGE-001-FUNC-001`, `T-PAGE-001-REG-001`, `T-SEARCH-001-FUNC-001`, `T-SEARCH-001-INT-001`, `T-FORM-001-FUNC-001`, `T-FORM-001-INT-001`, `T-API-001-INT-001`, `T-API-001-REG-001`, `T-DATA-001-REG-001` (17건 전량)
- **매핑·영향 범위 검증 명령**:
  ```bash
  .venv312/bin/python harness/check_mapping.py --diff baseline-modernize
  .venv312/bin/python manage.py test tests --verbosity=2
  ```
- **종료 기준 (Exit Criteria)**:
  - `.venv312/bin/python manage.py makemigrations --check --dry-run` 0건(미반영 모델 변경 없음)
  - `.venv312/bin/python manage.py test tests --verbosity=2` 17/17 `OK` (exit code 0)
  - 실제 `bakerydemodb` 실측: `Page` 31건(라이브 30건), `Image` 37건, 10개 URL/API 모두 HTTP `200`
  - `git diff baseline-modernize -- tests/` 출력 0줄

---

### Phase C — 최종 전후 비교 · 매핑/보안 검수 · 원격 Push
- **목적**: 주요 설계·호환 의사결정과 전후 실측 비교 리포트를 완성하고, 매핑 무결성·테스트 무변경·보안 점검을 마친 뒤 최종 커밋 및 원격 반영을 준비한다.
- **사전 조건**: Phase B 완료 및 17/17 전체 회귀 테스트 통과.
- **대상 항목**: 문서화(`notes/decisions.md`, `notes/report.md`), 매핑 검증, 보호 파일 무결성 및 보안 검수.
- **파일 범위**:
  - `notes/decisions.md`, `notes/report.md`, `notes/ROADMAP.md` (누적 리뷰 기록 갱신)
- **구체 실행 절차**:
  1. `notes/decisions.md`에 업그레이드 중 내린 주요 의사결정(예: `modeladmin` → `SnippetViewSet`, `wagtailfontawesome` 제거, 픽스처 보정 근거, DB 마이그레이션 전략) 기록.
  2. `notes/report.md`에 Before(`.venv`, Python 3.10.22/Django 4.0.10/Wagtail 2.16.3) vs After(`.venv312`, Python 3.12.16/Django 6.0/Wagtail 8.1) 실측 비교표(버전, `manage.py check`, DB 31/37, 10개 URL/API, 17/17 테스트 결과) 작성.
  3. `.venv312/bin/python harness/check_mapping.py`, `git diff baseline-modernize -- tests/`, `manage.py check --deploy`(참고 점검) 및 민감정보 노출/불필요 파일 혼입 여부 점검.
  4. 누적 리뷰 기록을 최종 갱신하고 승인 후 커밋 및 원격 Push 수행.
- **기대 산출물**: `notes/decisions.md`, `notes/report.md`, 최종 검증 통과 기록.
- **참조 Feature ID / Test ID**: 전체 9개 Feature ID (`F-NAV-001`~`F-DATA-001`) 및 17개 Test ID 최종 회귀 확인.
- **매핑·영향 범위 검증 명령**:
  ```bash
  .venv312/bin/python harness/check_mapping.py --diff baseline-modernize
  git diff baseline-modernize -- tests/
  ```
- **종료 기준 (Exit Criteria)**:
  - `harness/check_mapping.py` 종료 코드 `0` (`9 features, 17 tests validated`)
  - `git diff baseline-modernize -- tests/` 0줄 (테스트·스냅샷 무수정 증명)
  - `notes/decisions.md`, `notes/report.md` 완성 및 실제 명령 출력 증거 첨부
  - 보안 점검(시크릿 하드코딩/신규 노출 없음, 불필요 임시 파일 미추적) 완료

---

## 5. 단계별 누적 리뷰 기록 (Cumulative Stage Review Log)

각 Phase 종료 시 아래 표와 섹션에 실제 검증 명령 출력, 판정(PASS/FAIL), 후속 조치 사항을 누적 기록한다.

| 단계 | 커밋 / 태그 | 상태 | 핵심 검증 명령 및 실측 결과 | 리뷰 메모 / 후속 조치 |
| --- | --- | --- | --- | --- |
| Stage 1 (하네스·규약) | `2057101` | PASS | `.venv` 프로브 10개 URL 200, DB 31/37, `settings.local.json` 유효 | 완료 |
| Stage 2 (체크리스트·표준) | `08bef79` | PASS | 9개 Feature ID, 17개 Test ID 설계 완료 | 완료 |
| Stage 3 (기준선 테스트·매핑) | `d6d69bc` (`baseline-modernize`) | PASS | `.venv` 17/17 `OK`, `check_mapping.py` 0 오류 | 테스트 및 `tests/expected/` 동결 완료 |
| Stage 4 (갭 분석·로드맵) | `31c10aa` | PASS | `notes/gap.md`, `notes/ROADMAP.md` 작성 완료 | 완료 |
| Phase A (런타임·코드 업그레이드) | `eaca0cd` | PASS | `.venv312` (Python 3.12.16 / Django 6.0.11 / Wagtail 8.1.1), `manage.py check` 0 issues, `check_mapping.py --diff baseline-modernize` 0 오류 | 완료 |
| Phase B (픽스처·DB·전체 회귀) | `f6aaaf0` | PASS | `makemigrations --check --dry-run` (`No changes detected`), `migrate` + `update_index` (72 objects), 실 DB `Page=31`/`Image=37`·10개 URL 200(`/api/v2/pages/` 8800B 30건, `/api/v2/images/` 6805B 37건), `.venv312 manage.py test tests` **17/17 OK (3.615s)** | 완료 |
| Phase C (리포트·검수·Push) | _(커밋 예정)_ | PASS | `notes/decisions.md`·`notes/report.md` 완성, `check_mapping.py` 0 오류(`9 features, 17 tests`), `manage.py check` 0 issues, `git diff baseline-modernize -- tests/` 0줄, 보안·위생 검수 완료 | 모든 완료 기준 충족 |
