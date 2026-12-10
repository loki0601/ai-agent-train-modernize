# 기준선 실측 및 현대화 과제 (Problems & Baseline Evidence)

## 1. 원본 기준선 환경 실측 (`.venv/bin/python`)
- 기준 커밋: `e6ce35a` (`tag: legacy-start`, `bakerydemo 64a1021`, 2022-04-11)
- 로컬 타깃 파이썬 바이너리 확인: `../.tools/python/cpython-3.12.16-macos-aarch64-none`

### 1.1 런타임 및 핵심 패키지 버전
실행 명령:
```bash
.venv/bin/python -c "import sys, django, wagtail; print('Python:', sys.version.split()[0]); print('Django:', django.get_version()); print('Wagtail:', wagtail.__version__)"
```
실측 출력:
```text
Python: 3.10.22
Django: 4.0.10
Wagtail: 2.16.3
```
`requirements/base.txt` 원본 고정 범위:
- `Django>=4.0,<4.1`
- `django-dotenv==1.4.1`
- `wagtail>=2.16,<2.17`
- `wagtailfontawesome>=1.1.3,<1.2`
- `django-debug-toolbar>=3.2,<4`

### 1.2 `manage.py check` 결과
실행 명령:
```bash
.venv/bin/python manage.py check
```
실측 출력:
```text
UserWarning: Not reading .../bakerydemo/.env - it doesn't exist.
UserWarning: pkg_resources is deprecated as an API. ... (wagtailfontawesome/wagtail_hooks.py:2)
System check identified no issues (0 silenced).
```

### 1.3 기존 DB (`bakerydemodb`) 데이터 실측
실행 명령:
```bash
.venv/bin/python manage.py shell -c "from wagtail.core.models import Page; from wagtail.images.models import Image; from bakerydemo.blog.models import BlogPage; from bakerydemo.breads.models import BreadPage; from bakerydemo.locations.models import LocationPage; print('Total Pages:', Page.objects.count()); print('Live Pages (excluding root):', Page.objects.live().exclude(depth=1).count()); print('Total Images:', Image.objects.count()); print('BlogPage:', BlogPage.objects.count()); print('BreadPage:', BreadPage.objects.count()); print('LocationPage:', LocationPage.objects.count())"
```
실측 출력:
```text
Total Pages: 31
Live Pages (excluding root): 30
Total Images: 37
BlogPage: 6
BreadPage: 11
LocationPage: 6
```

### 1.4 주요 엔드포인트 HTTP 200 실측 (Django Test `Client`, `HTTP_HOST='localhost'`)
| 경로 | 상태 코드 | 응답 크기 | 비고 |
| --- | --- | --- | --- |
| `/` | `200` | `18762 bytes` | 홈 페이지 |
| `/blog/` | `200` | `14797 bytes` | 블로그 목록 |
| `/breads/` | `200` | `17683 bytes` | 빵 카탈로그 |
| `/locations/` | `200` | `10923 bytes` | 매장 위치 목록 |
| `/gallery/` | `200` | `10008 bytes` | 이미지 갤러리 |
| `/about/` | `200` | `8828 bytes` | 소개 페이지 |
| `/contact-us/` | `200` | `10183 bytes` | 문의 폼 페이지 |
| `/search/?q=bread` | `200` | `8955 bytes` | 검색 결과 |
| `/api/v2/pages/` | `200` | `8800 bytes` | `meta.total_count=30` |
| `/api/v2/images/` | `200` | `6805 bytes` | `meta.total_count=37` |

## 2. 현대화 시 예상되는 주요 문제점 (Python 3.10→3.12, Django 4.0→6.0, Wagtail 2.16→8.1)
1. **Wagtail 네임스페이스 및 API 대격변 (2.16 → 3.0 → 4/5/6/7 → 8.1)**:
   - `wagtail.core` → `wagtail`, `wagtail.admin.edit_handlers` → `wagtail.admin.panels`, `ImageChooserPanel`/`SnippetChooserPanel` 통합(`FieldPanel`), `StreamField(..., use_json_field=True)` 및 Wagtail 6+ 제거 항목 대응 필요.
   - `wagtail.api.v2` 설정 및 엔드포인트 동작 호환성 점검 필요.
2. **서드파티 패키지 비호환**:
   - `wagtailfontawesome`는 이미 `pkg_resources` deprecation 경고를 발생시키며 Python 3.12 / Wagtail 8.1과 호환되지 않을 가능성이 높아 대체 또는 제거 검토가 필요하다.
   - `django-dotenv==1.4.1`, `django-debug-toolbar` 등 오래된 의존성 점검 필요.
3. **Django 4.0 → 6.0 변경 사항**:
   - 설정 키(`STATICFILES_STORAGE` → `STORAGES` 등), URL/템플릿/모델/마이그레이션 호환성 점검 필요.
4. **기존 SQLite DB (`bakerydemodb`) 마이그레이션 연속성**:
   - Wagtail 2.16 스키마에서 Wagtail 8.1까지 기존 31개 페이지와 37개 이미지를 손실 없이 유지하며 마이그레이션하는 경로 검증이 필요하다.
