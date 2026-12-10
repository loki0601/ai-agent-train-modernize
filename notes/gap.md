# 코드 기반 갭 분석서 (Gap Analysis)

원본 기준선(**Python 3.10.22 / Django 4.0.10 / Wagtail 2.16.3**, 커밋 `d6d69bc`, 태그 `baseline-modernize`)에서 목표 런타임(**Python 3.12.16 / Django 6.0 / Wagtail 8.1**)으로 업그레이드할 때 실제로 충돌·제거되는 지점을 코드·설정·픽스처 실사 근거로 정리한다.

---

## 1. 핵심 갭 요약 표

| 번호 | 구분 | 현재 레거시 (2.16 / Django 4.0) | 목표 (Wagtail 8.1 / Django 6.0) | 주요 영향 파일 |
| --- | --- | --- | --- | --- |
| G-01 | Wagtail 코어 네임스페이스 | `wagtail.core.*` | `wagtail.*` (Wagtail 5.0 제거) | `settings/base.py`, `urls.py`, `models.py`, `blocks.py`, `navigation_tags.py`, `load_initial_data.py`, `search/views.py`, 기존 `migrations/*.py` |
| G-02 | 어드민 편집 패널 API | `wagtail.admin.edit_handlers`, `ImageChooserPanel`, `SnippetChooserPanel`, `StreamFieldPanel` | `wagtail.admin.panels` (`FieldPanel`, `InlinePanel`, `MultiFieldPanel`, `PageChooserPanel`) | `base/models.py`, `blog/models.py`, `breads/models.py`, `locations/models.py` |
| G-03 | `modeladmin` 제거 | `wagtail.contrib.modeladmin` (`ModelAdmin`, `ModelAdminGroup`, `modeladmin_register`) + 모델 `@register_snippet` 중복 | `wagtail.snippets.views.snippets.SnippetViewSet`, `SnippetViewSetGroup`, `register_snippet` (Wagtail 6.0 제거) | `settings/base.py`, `base/wagtail_hooks.py`, `base/models.py`, `breads/models.py` |
| G-04 | `wagtailfontawesome` 비호환 | `wagtailfontawesome>=1.1.3,<1.2` (`pkg_resources` 의존) | 패키지·앱·템플릿 태그 제거 (어드민 아이콘은 Wagtail 기본 아이콘 사용) | `requirements/base.txt`, `settings/base.py`, `templates/includes/head.html`, `base/blocks.py`, `base/wagtail_hooks.py` |
| G-05 | 검색 `Query` 모델 이동 | `wagtail.search.models.Query` | `wagtail.contrib.search_promotions.models.Query` (Wagtail 6.0+ 이동) | `bakerydemo/search/views.py` |
| G-06 | Django 5+/Wagtail 5+ 설정 제거 | `USE_L10N = True`, `BASE_URL = ...` | `USE_L10N` 제거(Django 5.0), `WAGTAILADMIN_BASE_URL`로 교체 | `settings/base.py`, `settings/dev.py`, `settings/production.py` |
| G-07 | 초기 픽스처 스키마 불일치 | `bakerydemo.json` 내 `wagtailsearch.query`/`querydailyhits`, `grouppagepermission.permission_type`, `Page.locale` 누락 | `wagtailsearchpromotions.*` 모델명 변환, 구 `grouppagepermission` 정리, `Page.locale` (`1`) 부여 | `bakerydemo/base/fixtures/bakerydemo.json` |
| G-08 | 신규 마이그레이션 및 런타임 | 2017~2019년 생성 마이그레이션, `runtime.txt` (`python-3.10.2`), `requirements/base.txt` | `base`/`blog` 등 Wagtail 8.1 모델 스키마 반영 신규 마이그레이션, `bakerydemodb` 업그레이드, `runtime.txt` (`python-3.12.16`) | `requirements/base.txt`, `runtime.txt`, `bakerydemo/*/migrations/` |

---

## 2. 항목별 상세 분석

### G-01. `wagtail.core.*` → `wagtail.*` 네임스페이스 변경
Wagtail 3.0에서 `wagtail.core`가 `wagtail`로 통합되었고 Wagtail 5.0에서 구 경로가 완전히 제거되었다.
- **설정·URL**:
  - `bakerydemo/settings/base.py:60` — `'wagtail.core'` → `'wagtail'`
  - `bakerydemo/urls.py:9` — `from wagtail.core import urls as wagtail_urls` → `from wagtail import urls as wagtail_urls`
- **애플리케이션 코드**:
  - `bakerydemo/base/models.py:16-17` (`wagtail.core.fields`, `wagtail.core.models`)
  - `bakerydemo/base/blocks.py:3` (`wagtail.core.blocks`)
  - `bakerydemo/base/templatetags/navigation_tags.py:3` (`wagtail.core.models`)
  - `bakerydemo/base/management/commands/load_initial_data.py:8` (`wagtail.core.models`)
  - `bakerydemo/blog/models.py:14-15` (`wagtail.core.fields`, `wagtail.core.models`)
  - `bakerydemo/breads/models.py:10-11` (`wagtail.core.fields`, `wagtail.core.models`)
  - `bakerydemo/locations/models.py:9,11` (`wagtail.core.fields`, `wagtail.core.models`)
  - `bakerydemo/search/views.py:5` (`wagtail.core.models`)
- **기존 마이그레이션 파일** (테스트 DB 마이그레이션 재생 시 `ModuleNotFoundError` 방지):
  - `bakerydemo/base/migrations/0001_initial.py` ~ `0006_char_field_remove_null.py`
  - `bakerydemo/blog/migrations/0001_initial.py`, `0003_auto_20170329_0055.py`
  - `bakerydemo/breads/migrations/0001_initial.py`, `0003_auto_20170329_0055.py`
  - `bakerydemo/locations/migrations/0001_initial.py`, `0003_auto_20170329_0055.py`
  - 내부 `import wagtail.core.blocks`, `import wagtail.core.fields` 및 `wagtail.core.*` 참조를 `wagtail.blocks`, `wagtail.fields`로 일괄 치환한다.
  - 참고: 템플릿의 `{% load wagtailcore_tags %}`는 Wagtail 8.1에서도 유효하므로 유지한다.

### G-02. 어드민 편집 패널 통합 (`wagtail.admin.panels`)
Wagtail 3.0~5.0에서 `wagtail.admin.edit_handlers`가 `wagtail.admin.panels`로 이동하고, `ImageChooserPanel`, `SnippetChooserPanel`, `StreamFieldPanel`이 모두 `FieldPanel`로 통합·제거되었다.
- `bakerydemo/base/models.py`: `edit_handlers`, `ImageChooserPanel`, `StreamFieldPanel` → `wagtail.admin.panels`의 `FieldPanel`, `FieldRowPanel`, `InlinePanel`, `MultiFieldPanel`, `PageChooserPanel`
- `bakerydemo/blog/models.py`: `edit_handlers`, `ImageChooserPanel`, `StreamFieldPanel`, `SnippetChooserPanel` → `wagtail.admin.panels` (`FieldPanel`, `InlinePanel`)
- `bakerydemo/breads/models.py`: `edit_handlers`, `ImageChooserPanel`, `StreamFieldPanel` → `wagtail.admin.panels` (`FieldPanel`, `MultiFieldPanel`)
- `bakerydemo/locations/models.py`: `edit_handlers`, `ImageChooserPanel`, `StreamFieldPanel` → `wagtail.admin.panels` (`FieldPanel`, `InlinePanel`)

### G-03. `wagtail.contrib.modeladmin` 제거 → `SnippetViewSet` 전환
Wagtail 6.0에서 `wagtail.contrib.modeladmin`이 코어에서 제거되었다.
- `bakerydemo/settings/base.py:57`: `'wagtail.contrib.modeladmin'` 제거.
- `bakerydemo/base/wagtail_hooks.py`: `ModelAdmin`/`ModelAdminGroup`/`modeladmin_register`를 `wagtail.snippets.views.snippets.SnippetViewSet`, `SnippetViewSetGroup` 및 `wagtail.snippets.models.register_snippet`으로 교체한다.
  - `BreadIngredientViewSet`, `BreadTypeViewSet`, `BreadCountryViewSet` → `BreadViewSetGroup`
  - `PeopleViewSet`, `FooterTextViewSet` → `BakeryViewSetGroup`
- **중복 등록 방지**: `bakerydemo/base/models.py` (`People`, `FooterText`) 및 `bakerydemo/breads/models.py` (`Country`, `BreadIngredient`, `BreadType`)에 붙은 `@register_snippet` 데코레이터를 제거하고 `wagtail_hooks.py`에서 `SnippetViewSetGroup`으로 단일 등록한다(중복 등록 시 `ImproperlyConfigured` 발생).

### G-04. `wagtailfontawesome` 제거
`wagtailfontawesome>=1.1.3,<1.2`는 `pkg_resources`를 사용하며 Wagtail 8.1 / Python 3.12와 비호환이다.
- `requirements/base.txt:4`: `wagtailfontawesome` 제거.
- `bakerydemo/settings/base.py:65`: `'wagtailfontawesome'` 제거.
- `bakerydemo/templates/includes/head.html:30-31`: `{% load wagtailfontawesome %}` 및 `{% fontawesome_css %}` 제거.
- `bakerydemo/base/blocks.py`, `bakerydemo/base/wagtail_hooks.py`: `fa-*` 커스텀 아이콘 문자열은 Wagtail 기본 SVG 아이콘(`pilcrow`, `media`, `folder-open-inverse`, `group`, `site` 등)으로 교체한다.

### G-05. 검색 `Query` 모델 경로 변경
Wagtail 6.0+에서 검색어 통계 모델 `Query`가 `wagtail.contrib.search_promotions.models`로 이동했다.
- `bakerydemo/search/views.py:6`: `from wagtail.search.models import Query` → `from wagtail.contrib.search_promotions.models import Query`.

### G-06. Django 5+/Wagtail 5+ 설정 키 정리
- `bakerydemo/settings/base.py:152`: Django 5.0에서 제거된 `USE_L10N = True` 삭제.
- `bakerydemo/settings/dev.py:8`, `bakerydemo/settings/production.py:34`: Wagtail 4.0+에서 폐기된 `BASE_URL`을 `WAGTAILADMIN_BASE_URL`로 교체.
- `bakerydemo/settings/base.py`: `WAGTAILSEARCH_BACKENDS` 및 `TEMPLATES` 옵션이 Django 6.0 / Wagtail 8.1 `manage.py check`에서 경고 없이 통과하도록 점검한다.

### G-07. 초기 픽스처(`bakerydemo/base/fixtures/bakerydemo.json`) 호환성 보정
실사 결과 `bakerydemo.json`에는 Wagtail 8.1 `loaddata` 시 실패하는 3가지 구 스키마 요소가 포함되어 있다:
1. `wagtailsearch.query` (3건), `wagtailsearch.querydailyhits` (3건) → `wagtailsearchpromotions.query`, `wagtailsearchpromotions.querydailyhits`로 모델명 변경.
2. `wagtailcore.grouppagepermission` (6건): Wagtail 5.2+에서 제거된 `permission_type` 필드 사용 → 신규 스키마에 맞지 않는 구 권한 엔트리 제거(또는 변환).
3. `wagtailcore.page` (31건 전부): `locale` 필드 누락 → Wagtail 4.0+에서 `Page.locale_id`가 `NOT NULL`이므로 기본 로케일(`"locale": 1`, 영어 `en`) 부여(및 필요 시 기본 `wagtailcore.locale` 정합성 확인).

### G-08. 의존성, 런타임, 신규 마이그레이션 및 실 DB 업그레이드
- `runtime.txt`: `python-3.10.2` → `python-3.12.16`.
- `requirements/base.txt`: `Django>=6.0,<6.1`, `wagtail>=8.1,<8.2`, `django-dotenv==1.4.1`, `django-debug-toolbar` (Django 6 호환 버전) 등으로 갱신.
- 신규 마이그레이션: Wagtail 8.1 기준 `base`, `blog` 등 모델 변경점(예: `StreamField` 정의/옵션, `FormField` 변경 등)을 `makemigrations`로 생성하고 기존 `bakerydemodb`에 `migrate` + `update_index`를 적용해 **페이지 31건·이미지 37건**이 무손실 유지되는지 검증한다.
