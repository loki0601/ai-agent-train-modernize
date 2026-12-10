# 테스트 표준화 설계서 (Test Standards)

본 문서는 `bakerydemo` 현대화 프로젝트에서 Stage 3 이후 작성할 테스트 스위트(`tests/`)와 추적 매핑(`harness/mapping.json`)의 공통 설계 기준을 정의한다.

---

## 1. 공통 Fixture 전략 (Test DB 초기화 및 격리)

### 1.1 `load_initial_data` 기반 테스트 DB 부트스트랩
- Django 테스트 러너는 실행 시 임시 테스트 DB를 생성하므로, 운영/로컬 `bakerydemodb` 파일을 직접 건드리지 않고 격리된 상태에서 기준선 데이터를 재현한다.
- 공통 베이스 테스트 클래스(`BakeryDemoTestCase`, `django.test.TestCase` 상속)의 `setUpTestData(cls)`에서 `call_command("load_initial_data")`를 1회 실행해 31개 페이지·37개 이미지·검색 인덱스를 적재한다.
- 미디어 파일 복사(`_copy_files`)가 저장소 워킹 트리의 `bakerydemo/media/`를 오염시키지 않도록 테스트 전용 임시 디렉터리(`tempfile.TemporaryDirectory`)로 `MEDIA_ROOT`를 격리(`@override_settings`)한다.
- 문의 폼 테스트(`F-FORM-001`) 등 이메일 발송이 동반되는 케이스는 `EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"`로 격리해 외부 메일 의존성을 제거한다.

### 1.2 테스트 간 격리 원칙
- `django.test.TestCase`의 트랜잭션 롤백을 기본으로 사용해 각 테스트 메서드가 DB 상태를 오염시키지 않도록 한다.
- 요청 호스트는 Wagtail `Site`(hostname=`localhost`)와 일치하도록 `Client(HTTP_HOST="localhost")`를 공통 클라이언트로 사용한다.
- 시각 의존 로직(`LocationPage.is_open()`)은 시스템 현재 시각에 따라 테스트가 흔들리지(flaky) 않도록 `unittest.mock.patch`로 기준 시각을 명시적으로 고정한다.

---

## 2. 공통 Factory / Helper 규칙
- 테스트 코드 내 반복적인 페이지 생성, 폼 페이로드 작성, JSON 파싱 보일러플레이트를 제거하기 위해 `tests/factories.py`(또는 `tests/helpers.py`)에 재사용 헬퍼를 모은다.
- **헬퍼 설계 규칙**:
  - **폼 페이로드 빌더**: `make_contact_form_payload(**overrides)` — 유효한 기본 5개 필드(`subject`, `your_name`, `your_email`, `purpose`, `body`) 딕셔너리를 반환하고, 테스트별로 누락·오류 필드만 `overrides`로 덮어쓴다.
  - **임시 페이지/컬렉션 빌더**: 경계값 테스트(예: 빈 `Collection`이 연결된 `GalleryPage`, 휴무일 `LocationOperatingHours`)는 기존 초기 데이터를 변조하지 않고 하위 임시 객체를 생성한다.
  - **클라이언트 헬퍼**: `get_json(client, url)` — HTTP 상태 코드와 JSON 디코딩 결과를 함께 반환해 API 단언을 간결하게 유지한다.
  - **네이밍**: 헬퍼는 `make_*`, `create_*`, `get_*` 접두사를 사용하고 테스트 메서드 자체(`test_*`)와 혼동되지 않게 분리한다.

---

## 3. 파라미터화 테스트 (Parameterized Testing — `subTest`)
- 유사한 URL 응답, 페이지네이션 경계값, 검색 쿼리, 폼 유효성 오류, API 페이지네이션 케이스는 중복 메서드를 복제하지 않고 `self.subTest(...)` 기반 데이터 주도 매트릭스로 작성한다.
- 각 케이스 튜플/딕셔너리에는 **케이스 이름(사유)**, **입력값**, **기대 상태/결과**를 명시해 실패 시 어느 경계값에서 깨졌는지 즉시 식별할 수 있게 한다.

예시 패턴:
```python
cases = [
    ("normal_query", "/search/?q=bread", 200, True),
    ("empty_query", "/search/?q=", 200, False),
    ("missing_q_param", "/search/", 200, False),
    ("nonexistent_keyword", "/search/?q=zzzznonexistent999", 200, False),
    ("invalid_page_param", "/search/?q=bread&page=abc", 200, True),
]
for label, url, expected_status, expect_results in cases:
    with self.subTest(case=label, url=url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, expected_status)
```

---

## 4. Given–When–Then 구조 및 외부 관찰 가능 단언 규칙

### 4.1 테스트 구조
- 모든 테스트 메서드(또는 `subTest` 블록)는 주석 또는 명확한 구획으로 **Given(사전 조건) → When(실행) → Then(기대 결과 검증)** 순서를 따른다.
- 테스트 메서드 독스트링 첫 줄에 대응하는 **Test ID**(`T-{DOMAIN}-{NNN}-{TYPE}-{NNN}`)를 표기해 코드와 `harness/mapping.json` 간의 가독성을 높인다.

### 4.2 외부 관찰 가능 동작 중심 단언
- **검증 대상 (허용)**:
  - HTTP 상태 코드 (`200`, `302`, `404`) 및 리다이렉트 대상 URL
  - HTML 응답 내 사용자에게 노출되는 핵심 텍스트·링크·폼 입력 요소·상태 문구
  - API v2 JSON 응답의 `Content-Type`, 최상위 키(`meta`, `items`), `meta.total_count`, 항목 스키마(`id`, `meta`, `title`)
  - 영속화 결과(`FormSubmission` 건수 증감, `Page`/`Image` 보존 건수)
  - `tests/expected/`에 동결된 기준선 스냅샷(API 구조, 핵심 목록 순서 등)과의 계약 일치 여부
- **금지 대상**:
  - Django/Wagtail 내부 프라이빗 메서드 호출 횟수, 내부 SQL 쿼리 문자열, 프레임워크 버전에 따라 자연스럽게 바뀌는 HTML 공백/해시/CSRF 토큰 원문 전체 비교.
  - 테스트 실패를 회피하기 위해 `baseline-modernize` 태그 이후 `tests/` 또는 `tests/expected/`를 완화·수정하는 행위.

---

## 5. 추적 매핑 및 자동 검증 기준 (`harness/mapping.json` & `harness/check_mapping.py`)

### 5.1 `harness/mapping.json` 스키마 기준
- 각 항목은 Feature ID를 키(또는 `features` 배열 요소)로 하여 다음 다대다(N:M) 관계를 선언한다:
  - `feature_id`: `^F-(NAV|BLOG|BREAD|LOC|PAGE|SEARCH|FORM|API|DATA)-\d{3}$`
  - `sources`: 실제 저장소에 존재하는 소스 파일 상대 경로 목록 (`bakerydemo/...`)
  - `tests`: 각 테스트의 `test_id` (`^T-(NAV|BLOG|BREAD|LOC|PAGE|SEARCH|FORM|API|DATA)-\d{3}-(FUNC|INT|REG|PERF)-\d{3}$`)와 실행 가능한 dotted test path (`tests.test_...TestClass.test_method`) 목록

### 5.2 `harness/check_mapping.py` 필수 검증 항목
1. **형식 검증**: 모든 `feature_id`, `test_id`가 정규식 및 허용 도메인/타입 사전(`CLAUDE.md` 3.1절)을 준수하는지 검사.
2. **도메인·번호 일치 검증**: `T-{DOMAIN}-{NNN}-...`의 `{DOMAIN}-{NNN}`이 소속 `F-{DOMAIN}-{NNN}`과 일치하는지 검사.
3. **유일성 검증**: 저장소 전체에서 중복 `feature_id` 또는 중복 `test_id`가 0건인지 검사.
4. **참조 무결성 검증**:
   - `sources`의 모든 파일 경로가 실제 디스크에 존재하는지 검사.
   - `tests`의 모든 파일 및 테스트 클래스·메서드 심볼이 실제 `tests/` 코드에 존재하는지 AST 또는 import 검사로 확인.
5. **완전성 검증**: `notes/FEATURE_CHECKLIST.md`에 등재된 모든 Feature ID가 `harness/mapping.json`에 빠짐없이 매핑되어 있는지 확인.

### 5.3 선택적 실행 및 전체 회귀 기준
- **개발 중 선택 실행**: `git diff --name-only`로 변경된 `bakerydemo/**` 파일과 `harness/mapping.json`의 `sources`를 교차 매칭해 영향받는 테스트 dotted path만 `.venv312/bin/python manage.py test <targets>`로 우선 실행한다.
- **단계 완료 및 최종 병합 전**: 반드시 전체 스위트(`.venv312/bin/python manage.py test`)와 매핑 검증(`.venv312/bin/python harness/check_mapping.py`)을 전량 통과시킨다.
