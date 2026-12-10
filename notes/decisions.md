# 설계 및 현대화 의사결정 기록 (Decisions)

`bakerydemo` 레거시(Python 3.10.22 / Django 4.0.10 / Wagtail 2.16.3)를 Python 3.12.16 / Django 6.0.11 / Wagtail 8.1.1로 업그레이드하면서 내린 주요 아키텍처·호환성 의사결정과 근거를 기록한다.

---

## D-01. 원본 `.venv` 읽기 전용 보존 및 `.venv312` 타깃 환경 분리
- **결정**: 원본 `.venv`(Python 3.10.22 / Django 4.0.10 / Wagtail 2.16.3)는 단 하나의 패키지도 변경하지 않고 읽기 전용 기준선으로 유지하고, 로컬 툴체인(`../.tools/python/cpython-3.12.16-macos-aarch64-none/bin/python3.12`)으로 `.venv312`를 별도 생성해 업그레이드했다.
- **근거**: 업그레이드 전후 동작·API 응답 바이트·테스트 속도를 동일 머신에서 재현 가능하게 비교하고, 기준선 회귀 시 즉시 대조할 수 있어야 하기 때문이다.

## D-02. `baseline-modernize` 태그 이후 `tests/` 및 `tests/expected/` 완전 동결
- **결정**: Stage 3에서 작성·검증한 `tests/`와 `tests/expected/baseline.json`을 `baseline-modernize`(`d6d69bc`) 태그로 고정하고, Phase A~C 동안 단 한 줄도 수정하지 않았다. 테스트 헬퍼(`tests/helpers.py`)는 `wagtail.core`를 직접 임포트하지 않고 `django.apps.apps.get_model("wagtailcore", ...)`를 사용하도록 설계했다.
- **근거**: 테스트를 완화해 통과시키는 "목표 이동(moving the goalposts)"을 원천 차단하고, Wagtail 2.16과 Wagtail 8.1 양쪽에서 동일한 계약으로 기능 보존을 객관적으로 증명하기 위함이다.

## D-03. `wagtail.contrib.modeladmin` → `SnippetViewSet` / `SnippetViewSetGroup` 전환
- **결정**: Wagtail 6.0에서 코어 제거된 `wagtail.contrib.modeladmin`을 서드파티 `wagtail-modeladmin`으로 연명하지 않고, Wagtail 공식 표준인 `wagtail.snippets.views.snippets.SnippetViewSet` 및 `SnippetViewSetGroup`으로 전환했다(`bakerydemo/base/wagtail_hooks.py`). 동시에 `base/models.py`·`breads/models.py`의 중복 `@register_snippet` 데코레이터를 제거했다.
- **근거**: 외부 의존성을 줄이고 Wagtail 8.1 장기 지원 경로에 맞추기 위함이며, `SnippetViewSetGroup`과 모델 `@register_snippet`이 공존하면 중복 등록(`ImproperlyConfigured`) 오류가 발생하므로 단일 등록 지점(`wagtail_hooks.py`)으로 통합했다.

## D-04. `wagtailfontawesome` 패키지 및 템플릿 태그 제거
- **결정**: `wagtailfontawesome>=1.1.3,<1.2`를 `requirements/base.txt`, `INSTALLED_APPS`, `templates/includes/head.html`에서 제거하고, `base/blocks.py`와 `base/wagtail_hooks.py`의 `fa-*` 어드민 아이콘을 Wagtail 기본 SVG 아이콘(`openquote`, `pilcrow`, `media`, `folder-open-inverse`, `group`, `site`)으로 교체했다.
- **근거**: `wagtailfontawesome`은 제거 예정인 `pkg_resources`에 의존하며 Wagtail 8.1 / Python 3.12와 호환되지 않는다. Wagtail 8.1은 내장 SVG 아이콘 세트를 제공하므로 추가 패키지 없이 깔끔하게 대체 가능하다.

## D-05. 기존 마이그레이션 파일의 `wagtail.core.*` 임포트 정리 + 신규 마이그레이션 생성
- **결정**: 2017~2019년에 생성된 4개 앱의 기존 마이그레이션 8개 파일에서 제거된 `wagtail.core.` 참조만 `wagtail.`로 치환하고, Wagtail 8.1 모델 스키마 변경점은 신규 마이그레이션(`base.0007`, `blog.0004`, `breads.0004`, `locations.0005`)으로 정식 생성해 실제 `bakerydemodb`에 적용했다.
- **근거**: 기존 마이그레이션을 삭제·재생성(squash/reset)하면 기존 `bakerydemodb`의 `django_migrations` 이력과 충돌해 데이터 무손실 업그레이드가 깨진다. 임포트 경로만 최소 보정하고 신규 마이그레이션을 누적 적용함으로써 테스트 DB 재생성과 실 DB 업그레이드를 모두 무결하게 통과시켰다.

## D-06. `bakerydemo.json` 픽스처의 Wagtail 8.1 스키마 정합 보정
- **결정**: `bakerydemo/base/fixtures/bakerydemo.json`에서 ① `wagtailsearch.query`/`querydailyhits` 6건의 모델명을 `wagtailsearchpromotions.*`로 갱신, ② Wagtail 5.2+에서 제거된 `permission_type` 필드를 사용하는 구 `wagtailcore.grouppagepermission` 6건 제거, ③ `NOT NULL` 제약이 강화된 `wagtailcore.page` 31건에 `"locale": 1`을 부여했다.
- **근거**: `load_initial_data` 명령이 테스트 DB 부트스트랩에 사용되므로, 초기 픽스처가 Wagtail 8.1 스키마와 일치해야 격리된 테스트 스위트가 동일 데이터(31 페이지, 37 이미지)를 재현할 수 있다.

## D-07. 보안·운영 경계 유지
- **결정**: 기존 데모 프로젝트의 로컬 개발용 설정(`settings/base.py`의 데모 `SECRET_KEY`, `GOOGLE_MAP_API_KEY`, `DEBUG = True`)은 본 현대화 범위(기능·데이터·런타임 업그레이드) 밖의 운영 시크릿 관리 영역으로 간주해 임의 변경하지 않았으며, 신규 시크릿 하드코딩이나 민감 파일 추가가 없음을 확인했다.
- **근거**: `production.py`는 이미 환경변수(`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`) 오버라이드를 지원하며, 로컬 데모 동작과 테스트 호환성을 해치지 않는 최소 변경 원칙을 유지했다.
