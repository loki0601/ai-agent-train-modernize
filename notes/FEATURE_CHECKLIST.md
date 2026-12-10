# 기능 체크리스트 (Feature Checklist)

본 문서는 `bakerydemo` 레거시(Python 3.10.22 / Django 4.0.10 / Wagtail 2.16.3)에서 Python 3.12 / Django 6 / Wagtail 8.1로 현대화할 때 **외부에서 관찰 가능한 모든 기능**을 단일 체크리스트로 관리한다. 모든 ID는 `CLAUDE.md`의 `F-{DOMAIN}-{NNN}` 및 `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}` 규약을 따른다.

---

## 1. 기능별 상세 명세

### F-NAV-001 — 홈 화면 및 상단 내비게이션 / 모바일 메뉴 토글
- **기능명**: 홈 화면 렌더링, 전역 상단 메뉴·푸터 및 모바일 메뉴 토글
- **목적**: 사이트 루트(`/`) 접속 시 히어로·프로모션·추천 섹션과 전역 헤더(브랜드 로고, 검색창, 모바일 토글 버튼, 최상위 메뉴)·푸터가 정상 표시되는지 보장한다.
- **사전 조건**: `Site`(localhost)의 `root_page`가 `HomePage`로 연결되어 있고, `show_in_menus=True`인 공개(live) 하위 페이지와 `FooterText` 스니펫이 존재한다.
- **입력**: `GET /` (기본 호스트 `localhost`), 및 하위 페이지 경로(`GET /about/`)
- **실행 행동**: Wagtail 페이지 서빙으로 `HomePage` 및 `base.html` → `includes/header.html`, `navigation_tags.top_menu`, `navigation_tags.breadcrumbs`, `navigation_tags.get_footer_text`가 렌더링된다.
- **기대 결과**:
  - HTTP `200`, `The Wagtail Bakery` 브랜드 로고와 `hero_text`, `hero_cta` 출력
  - 모바일 메뉴 토글 버튼(`button.navbar-toggle`, `data-target="#main-navigation"`, `aria-label="Mobile menu"`) 및 `#main-navigation` 컨테이너 존재
  - 상단 메뉴에 `in_menu()` 공개 하위 페이지 링크(Breads, Locations, Blog, Gallery, About, Contact us 등) 출력
  - 홈(`depth <= 2`)에서는 브레드크럼 비노출, 하위 페이지(`depth > 2`)에서는 브레드크럼 노출, 푸터 텍스트 출력
- **데이터 구축 흐름**:
  `초기 상태(빈 테스트 DB)` → `사전 데이터(load_initial_data: HomePage, 하위 인덱스 페이지, FooterText)` → `입력(GET /, GET /about/)` → `기대 결과(200 OK, 헤더/토글/메뉴/푸터/브레드크럼 검증)`
- **커버리지 표**:
  | 구분 | 입력/조건 예시 | 기대 결과 | 선정 근거 |
  | --- | --- | --- | --- |
  | 정상값 | `GET /` (공개 `HomePage` + 하위 메뉴 6개) | `200`, 로고·토글 버튼·상단 메뉴·추천 섹션·푸터 표시 | 핵심 진입점 및 전역 레이아웃 검증 |
  | 경계값 | `GET /about/` (`depth=3` 하위 페이지) | `200`, 상단 메뉴 `active` 클래스 및 브레드크럼 표시 | `depth <= 2` vs `depth > 2` 분기 경계 검증 |
  | 비정상/누락값 | `GET /nonexistent-page-xyz/` | `404` 응답 | 존재하지 않는 경로의 표준 오류 처리 확인 |
- **관련 소스코드 경로**:
  - `bakerydemo/base/models.py` (`HomePage`, `FooterText`)
  - `bakerydemo/base/templatetags/navigation_tags.py` (`get_site_root`, `top_menu`, `breadcrumbs`, `get_footer_text`)
  - `bakerydemo/templates/base.html`, `bakerydemo/templates/includes/header.html`, `bakerydemo/templates/includes/footer.html`, `bakerydemo/templates/base/home_page.html`
- **연계/의존 관계**: `F-DATA-001` (`Site`, `HomePage`, `FooterText` 데이터), 모든 페이지 기능(`F-BLOG-001`~`F-FORM-001`)의 공통 레이아웃 기반.

---

### F-BLOG-001 — 블로그 목록 정렬 순서 및 태그 필터링
- **기능명**: 블로그 목록 최신순 정렬, 상세 조회 및 태그 아카이브 필터링
- **목적**: `/blog/` 목록이 발행일(`date_published`) 내림차순으로 정렬되고, `RoutablePageMixin` 기반 `/blog/tags/<slug>/` 태그 필터링과 미존재 태그 리다이렉트가 유지됨을 보장한다.
- **사전 조건**: `BlogIndexPage` 하위에 발행일과 태그가 서로 다른 `BlogPage` 6건이 공개 상태로 존재한다.
- **입력**: `GET /blog/`, `GET /blog/<slug>/`, `GET /blog/tags/<tag_slug>/`, `GET /blog/tags/`, `GET /blog/tags/<unknown>/`
- **실행 행동**: `BlogIndexPage.get_context()`는 `order_by('-date_published')`로 글을 조회하고, `tag_archive()` 라우트는 `Tag.objects.get(slug=tag)` 성공 시 필터링 렌더링, 실패 시 안내 메시지 추가 후 `/blog/`로 `302` 리다이렉트한다.
- **기대 결과**:
  - `GET /blog/`: `200`, 6건의 글이 `date_published` 내림차순(`icelandic-baking` 2019-03-21 → `desserts-benefits` 2019-02-24 → … → `wild-yeast` 2019-01-12)으로 노출
  - `GET /blog/tags/yeast/`: `200`, `yeast` 태그가 달린 글만 포함
  - `GET /blog/tags/nonexistent-tag-xyz/` 및 `GET /blog/tags/`: `302` → `/blog/` 리다이렉트(미존재 태그 시 안내 메시지 포함)
- **데이터 구축 흐름**:
  `초기 상태(빈 DB)` → `사전 데이터(BlogIndexPage + BlogPage 6건 + Tag 8개)` → `입력(목록/상세/유효 태그/무효 태그 요청)` → `기대 결과(정렬 순서, 필터 결과 집합, 302 리다이렉트)`
- **커버리지 표**:
  | 구분 | 입력/조건 예시 | 기대 결과 | 선정 근거 |
  | --- | --- | --- | --- |
  | 정상값 | `GET /blog/`, `GET /blog/tags/yeast/` | `200`, 발행일 내림차순 정렬 및 `yeast` 태그 글만 표시 | 목록 정렬 및 태그 필터 핵심 계약 |
  | 경계값 | `GET /blog/tags/dessert/` (단일 글 매칭 태그) | `200`, `desserts-benefits` 1건만 표시 | 결과 1건 경계 조건 확인 |
  | 비정상/누락값 | `GET /blog/tags/nonexistent-tag-xyz/`, `GET /blog/tags/` | `302` → `/blog/` 리다이렉트 | `Tag.DoesNotExist` 예외 분기 및 빈 태그 경로 확인 |
- **관련 소스코드 경로**:
  - `bakerydemo/blog/models.py` (`BlogIndexPage`, `BlogPage`, `BlogPageTag`, `BlogPeopleRelationship`)
  - `bakerydemo/templates/blog/blog_index_page.html`, `bakerydemo/templates/blog/blog_page.html`
- **연계/의존 관계**: `F-NAV-001` (공통 레이아웃), `F-SEARCH-001` (`BlogPage` 검색 대상), `F-DATA-001` (`BlogPage` 6건, `People` 작성자).

---

### F-BREAD-001 — 빵 목록 및 상세의 원산지·종류 표시
- **기능명**: 빵 카탈로그 목록(페이지네이션 포함) 및 상세의 원산지·종류·재료 표시
- **목적**: `/breads/` 목록과 개별 `BreadPage` 상세에서 원산지(`Country`), 빵 종류(`BreadType`), 재료(`BreadIngredient`) 메타데이터와 페이지네이션 예외 처리가 유지됨을 보장한다.
- **사전 조건**: `BreadsIndexPage` 하위에 `BreadPage` 11건과 관련 `Country`, `BreadType`, `BreadIngredient` 스니펫이 존재한다.
- **입력**: `GET /breads/`, `GET /breads/?page=<n>`, `GET /breads/<slug>/`
- **실행 행동**: `BreadsIndexPage.paginate()`가 12건 단위 페이지네이션을 수행하고(`PageNotAnInteger` → 1페이지, `EmptyPage` → 마지막 페이지), `BreadPage` 상세가 `origin`, `bread_type`, `ingredients`를 렌더링한다.
- **기대 결과**:
  - `GET /breads/`: `200`, 11건의 빵 목록 표시
  - `GET /breads/anadama-bread/`: `200`, 제목 `Anadama`, 원산지 `United States (New England)`, 종류 `Yeast bread` 표시
  - `GET /breads/?page=abc`, `GET /breads/?page=999`: `200`, 500 오류 없이 안전하게 1/마지막 페이지 반환
- **데이터 구축 흐름**:
  `초기 상태(빈 DB)` → `사전 데이터(BreadsIndexPage + BreadPage 11건 + Country/BreadType/BreadIngredient)` → `입력(목록/페이지 쿼리/상세 요청)` → `기대 결과(200 OK, 원산지·종류·페이지네이션 안전성)`
- **커버리지 표**:
  | 구분 | 입력/조건 예시 | 기대 결과 | 선정 근거 |
  | --- | --- | --- | --- |
  | 정상값 | `GET /breads/`, `GET /breads/anadama-bread/` | `200`, 목록 11건 및 원산지·종류 텍스트 포함 | 카탈로그 목록·상세 메타데이터 계약 |
  | 경계값 | `GET /breads/?page=1`, `GET /breads/?page=999` | `200`, 첫 페이지/마지막 페이지로 안전 폴백 | `Paginator` 12건/페이지 경계 및 `EmptyPage` 처리 |
  | 비정상/누락값 | `GET /breads/?page=invalid`, `GET /breads/no-such-bread/` | 각각 `200`(1페이지 폴백), `404` | `PageNotAnInteger` 분기 및 미존재 슬러그 검증 |
- **관련 소스코드 경로**:
  - `bakerydemo/breads/models.py` (`BreadsIndexPage`, `BreadPage`, `Country`, `BreadType`, `BreadIngredient`)
  - `bakerydemo/templates/breads/breads_index_page.html`, `bakerydemo/templates/breads/bread_page.html`
- **연계/의존 관계**: `F-NAV-001`, `F-SEARCH-001` (`BreadPage` 검색 대상), `F-DATA-001` (`BreadPage` 11건).

---

### F-LOC-001 — 매장 목록 및 상세의 영업시간·영업 상태 문구
- **기능명**: 매장 목록(제목순) 및 상세의 주소·영업시간·현재 영업 상태(`is_open`) 표시
- **목적**: `/locations/` 목록이 제목순으로 노출되고, 개별 `LocationPage`에서 요일별 영업시간(휴무일 포함), 주소, 위경도(`lat`/`long`) 및 `is_open()`에 따른 영업 상태 문구가 정확히 렌더링됨을 보장한다.
- **사전 조건**: `LocationsIndexPage` 하위에 `LocationPage` 6건과 각 매장의 `LocationOperatingHours`가 존재한다.
- **입력**: `GET /locations/`, `GET /locations/<slug>/` (현재 시각 제어 포함: 영업 중 시각 vs 마감 시각)
- **실행 행동**: `LocationsIndexPage.get_context()`는 `order_by('title')`로 매장을 정렬한다. `LocationPage.is_open()`은 현재 요일·시각과 `operating_hours`를 비교해 `True`/`False`를 반환하고 템플릿이 상태 문구를 분기 출력한다.
- **기대 결과**:
  - `GET /locations/`: `200`, 6개 매장 제목순 출력
  - `GET /locations/new-york/`: `200`, 주소, `Opening hours` 요일별 시간 및 위경도 스크립트 변수 출력
  - 영업 중 시각: `"This location is currently open"` 출력 / 영업 외 시각: `"Sorry, this location is currently closed"` 출력
- **데이터 구축 흐름**:
  `초기 상태(빈 DB)` → `사전 데이터(LocationsIndexPage + LocationPage 6건 + LocationOperatingHours)` → `입력(목록/상세 요청 + 시각 조건)` → `기대 결과(200 OK, 정렬, 영업시간, 상태 문구 분기)`
- **커버리지 표**:
  | 구분 | 입력/조건 예시 | 기대 결과 | 선정 근거 |
  | --- | --- | --- | --- |
  | 정상값 | `GET /locations/`, `GET /locations/new-york/` (영업 시간 내) | `200`, 매장 목록·영업시간·`"This location is currently open"` | 영업 중 정상 분기 검증 |
  | 경계값 | `LocationPage.is_open()` 마감 직후/영업 외 시각 또는 휴무일(`closed=True`) | `False`, `"Sorry, this location is currently closed"` / `"Closed"` | 영업/마감 경계 및 휴무일 표시 검증 |
  | 비정상/누락값 | `GET /locations/unknown-store/` | `404` | 존재하지 않는 매장 경로 확인 |
- **관련 소스코드 경로**:
  - `bakerydemo/locations/models.py` (`LocationsIndexPage`, `LocationPage`, `LocationOperatingHours`, `OperatingHours`), `bakerydemo/locations/choices.py`
  - `bakerydemo/templates/locations/locations_index_page.html`, `bakerydemo/templates/locations/location_page.html`
- **연계/의존 관계**: `F-NAV-001`, `F-SEARCH-001` (`LocationPage` 검색 대상), `F-DATA-001` (`LocationPage` 6건).

---

### F-PAGE-001 — 갤러리 및 소개 페이지 표시
- **기능명**: 컬렉션 기반 갤러리(`/gallery/`) 및 표준 콘텐츠 페이지(`/about/`) 렌더링
- **목적**: `GalleryPage`가 지정된 `Collection`의 이미지들을 `gallery` 템플릿 태그로 정상 출력하고, `StandardPage`(`/about/`)가 소개·본문 StreamField를 오류 없이 렌더링함을 보장한다.
- **사전 조건**: `GalleryPage`에 유효한 `Collection`과 소속 `Image`가 연결되어 있고, `StandardPage`(`/about/`)가 공개되어 있다.
- **입력**: `GET /gallery/`, `GET /about/`
- **실행 행동**: `gallery_tags.gallery`가 `Image.objects.filter(collection=gallery)`를 조회해 썸네일 렌디션과 함께 출력하고, `StandardPage`가 `BaseStreamBlock` 본문을 렌더링한다.
- **기대 결과**:
  - `GET /gallery/`: `200`, 컬렉션 소속 이미지 태그(`<img>`) 렌더링
  - `GET /about/`: `200`, 페이지 제목·소개·본문 콘텐츠 렌더링
- **데이터 구축 흐름**:
  `초기 상태(빈 DB)` → `사전 데이터(GalleryPage + Collection + Images, StandardPage)` → `입력(GET /gallery/, GET /about/)` → `기대 결과(200 OK, 갤러리 이미지 목록 및 소개 본문)`
- **커버리지 표**:
  | 구분 | 입력/조건 예시 | 기대 결과 | 선정 근거 |
  | --- | --- | --- | --- |
  | 정상값 | `GET /gallery/`, `GET /about/` | `200`, 컬렉션 이미지와 소개 본문 표시 | 표준 페이지 및 이미지 컬렉션 태그 계약 |
  | 경계값 | 이미지가 없는 빈 `Collection`에 연결된 `GalleryPage` | `200`, 예외 없이 빈 갤러리 영역 렌더링 | 빈 컬렉션 시 템플릿 오류 방지 |
  | 비정상/누락값 | `collection=None`인 `GalleryPage` | `200`, 예외 없이 안전 렌더링 | 외래키 `null=True` 허용 모델 계약 확인 |
- **관련 소스코드 경로**:
  - `bakerydemo/base/models.py` (`GalleryPage`, `StandardPage`), `bakerydemo/base/blocks.py` (`BaseStreamBlock`)
  - `bakerydemo/base/templatetags/gallery_tags.py` (`gallery`)
  - `bakerydemo/templates/base/gallery_page.html`, `bakerydemo/templates/base/standard_page.html`, `bakerydemo/templates/tags/gallery.html`
- **연계/의존 관계**: `F-NAV-001`, `F-DATA-001` (이미지 37건 및 컬렉션).

---

### F-SEARCH-001 — 통합 검색 (글·빵·매장 검색 및 빈 검색어 처리)
- **기능명**: 블로그·빵·매장 통합 검색, 검색어 히트 기록 및 페이지네이션
- **목적**: `/search/?q=...` 요청 시 `BlogPage`, `BreadPage`, `LocationPage`를 아우르는 검색 결과를 반환하고, 빈 검색어·결과 없음·잘못된 페이지 번호를 안전하게 처리함을 보장한다.
- **사전 조건**: 초기 데이터 적재 후 `update_index`로 검색 인덱스가 최신화되어 있다.
- **입력**: `GET /search/?q=bread`, `GET /search/?q=`, `GET /search/`, `GET /search/?q=zzzznonexistent999`, `GET /search/?q=bread&page=abc`
- **실행 행동**: `bakerydemo.search.views.search`가 DB 검색 백엔드 기준으로 3개 모델(`BlogPage`, `BreadPage`, `LocationPage`)의 live 결과를 합산해 `Page` 쿼리셋을 구성하고 `Query.get(q).add_hit()` 및 10건 단위 페이지네이션을 수행한다.
- **기대 결과**:
  - `GET /search/?q=bread`: `200`, 관련 페이지 결과 1건 이상 노출 및 `search_query` 반영
  - `GET /search/?q=` 또는 `GET /search/`: `200`, 결과 없음(`Page.objects.none()`)으로 안전 렌더링
  - `GET /search/?q=zzzznonexistent999`: `200`, 매칭 없음 안내 출력
  - `GET /search/?q=bread&page=invalid` / `page=999`: `200`, 1페이지/마지막 페이지 폴백
- **데이터 구축 흐름**:
  `초기 상태(빈 DB)` → `사전 데이터(load_initial_data + update_index)` → `입력(키워드/빈값/미매칭/페이지 파라미터)` → `기대 결과(200 OK, 결과 목록/빈 결과/폴백)`
- **커버리지 표**:
  | 구분 | 입력/조건 예시 | 기대 결과 | 선정 근거 |
  | --- | --- | --- | --- |
  | 정상값 | `GET /search/?q=bread`, `GET /search/?q=sourdough` | `200`, 매칭된 `BlogPage`/`BreadPage`/`LocationPage` 결과 표시 | 3개 도메인 통합 검색 핵심 계약 |
  | 경계값 | `GET /search/?q=`, `GET /search/?q=zzzznonexistent999` | `200`, 빈 결과 안전 처리 | 빈 쿼리 및 0건 결과 분기 검증 |
  | 비정상/누락값 | `GET /search/` (`q` 누락), `GET /search/?q=bread&page=abc` | `200`, 예외 없이 1페이지/빈 결과 반환 | 누락 파라미터 및 `PageNotAnInteger` 방어 확인 |
- **관련 소스코드 경로**:
  - `bakerydemo/search/views.py` (`search`)
  - `bakerydemo/urls.py` (`path('search/', ...)`)
  - `bakerydemo/templates/search/search_results.html`, `bakerydemo/templates/search/search_box.html`
- **연계/의존 관계**: `F-BLOG-001`, `F-BREAD-001`, `F-LOC-001` (검색 대상 모델 및 `search_fields`).

---

### F-FORM-001 — 문의 폼 조회·제출·유효성 검증 및 감사 화면
- **기능명**: `/contact-us/` Wagtail 문의 폼 조회, 유효성 검증, 제출 저장 및 감사 페이지 표시
- **목적**: `FormPage(AbstractEmailForm)`의 5개 필수 입력 필드(`subject`, `your_name`, `your_email`, `purpose`, `body`)가 정상 렌더링되고, 유효 제출 시 감사 화면 표시 및 제출 레코드 저장, 누락/오류 시 에러 메시지 반환을 보장한다.
- **사전 조건**: `/contact-us/`에 5개 필수 `FormField`를 가진 `FormPage`가 공개되어 있으며 테스트 환경 이메일 백엔드는 메모리/콘솔 백엔드로 격리된다.
- **입력**: `GET /contact-us/`, `POST /contact-us/` (유효 페이로드 / 필수값 누락 / 잘못된 이메일 형식)
- **실행 행동**: `AbstractEmailForm.serve()`가 GET 시 폼 렌더링, POST 시 폼 유효성 검증 후 성공이면 `FormSubmission` 저장 + `form_page_landing.html` 렌더링, 실패이면 에러와 함께 `form_page.html` 재렌더링한다.
- **기대 결과**:
  - `GET /contact-us/`: `200`, 5개 필드(`subject`, `your_name`, `your_email`, `purpose`, `body`) 입력 요소 노출
  - 유효 `POST /contact-us/`: `200`, `thank_you_text`가 포함된 감사 화면 렌더링 및 `FormSubmission` 1건 증가
  - 무효 `POST /contact-us/`(필수값 누락 또는 잘못된 이메일): `200`, 폼 오류 메시지 표시 및 `FormSubmission` 미증가
- **데이터 구축 흐름**:
  `초기 상태(빈 DB)` → `사전 데이터(FormPage + 5개 FormField)` → `입력(GET / 유효 POST / 무효 POST)` → `기대 결과(폼 렌더링, 감사 화면+DB 저장, 검증 오류+미저장)`
- **커버리지 표**:
  | 구분 | 입력/조건 예시 | 기대 결과 | 선정 근거 |
  | --- | --- | --- | --- |
  | 정상값 | 5개 필수 필드 모두 유효 값으로 `POST /contact-us/` | `200`, 감사 화면(`thank_you_text`) 표시, `FormSubmission` +1 | 정상 제출 E2E 계약 |
  | 경계값 | `purpose` 드롭다운의 허용 선택지 중 첫 번째 값으로 제출 | `200`, 유효 선택지 통과 및 저장 | `dropdown` 필드 choices 경계 확인 |
  | 비정상/누락값 | 빈 `POST {}`, `your_email='not-an-email'`, 미허용 `purpose` | `200`, 폼 유효성 에러 출력, `FormSubmission` 0건 증가 | 필수값·이메일·드롭다운 검증 보장 |
- **관련 소스코드 경로**:
  - `bakerydemo/base/models.py` (`FormPage`, `FormField`)
  - `bakerydemo/templates/base/form_page.html`, `bakerydemo/templates/base/form_page_landing.html`
- **연계/의존 관계**: `F-NAV-001` (공통 레이아웃), Django `EMAIL_BACKEND` 설정.

---

### F-API-001 — 외부 연동 API v2 (`/api/v2/pages/` 및 `/api/v2/images/`)
- **기능명**: Wagtail API v2 페이지·이미지 목록/상세 JSON 응답 스키마 및 건수 보장
- **목적**: 외부 클라이언트가 소비하는 `/api/v2/pages/` 및 `/api/v2/images/` 엔드포인트의 HTTP 상태, 최상위 JSON 구조(`meta.total_count`, `items`), 항목 필드(`id`, `meta`, `title`), 페이지네이션 및 404 계약이 업그레이드 후에도 동일하게 유지됨을 보장한다.
- **사전 조건**: `bakerydemo.api.api_router`가 `/api/v2/`에 마운트되어 있고 초기 데이터(라이브 페이지 30건, 이미지 37건)가 적재되어 있다.
- **입력**: `GET /api/v2/pages/`, `GET /api/v2/images/`, `GET /api/v2/pages/?limit=5&offset=0`, `GET /api/v2/pages/<id>/`, `GET /api/v2/pages/999999/`
- **실행 행동**: `PagesAPIViewSet` / `ImagesAPIViewSet`이 JSON 직렬화 응답을 반환한다.
- **기대 결과**:
  - `GET /api/v2/pages/`: `200`, `application/json`, `meta.total_count == 30`, `items` 각 요소에 `id`, `meta`, `title` 키 존재
  - `GET /api/v2/images/`: `200`, `application/json`, `meta.total_count == 37`, `items` 각 요소에 `id`, `meta`, `title` 키 존재
  - `GET /api/v2/pages/?limit=5&offset=0`: `200`, `len(items) == 5`, `meta.total_count == 30`
  - `GET /api/v2/pages/999999/`: `404`
- **데이터 구축 흐름**:
  `초기 상태(빈 DB)` → `사전 데이터(load_initial_data: 라이브 페이지 30, 이미지 37)` → `입력(목록/페이지네이션/단건/미존재 ID 요청)` → `기대 결과(JSON 스키마, total_count, 404)`
- **커버리지 표**:
  | 구분 | 입력/조건 예시 | 기대 결과 | 선정 근거 |
  | --- | --- | --- | --- |
  | 정상값 | `GET /api/v2/pages/`, `GET /api/v2/images/` | `200`, `total_count` 30 / 37 및 필수 키(`id`, `meta`, `title`) 존재 | 외부 연동 핵심 스키마·건수 계약 |
  | 경계값 | `GET /api/v2/pages/?limit=1&offset=0`, `offset=30` | `200`, 각각 `len(items)==1`, `len(items)==0` (`total_count==30`) | 페이지네이션 하한/상한 경계 검증 |
  | 비정상/누락값 | `GET /api/v2/pages/999999/`, `GET /api/v2/images/999999/` | `404` JSON 오류 응답 | 미존재 리소스 상태 코드 계약 |
- **관련 소스코드 경로**:
  - `bakerydemo/api.py` (`api_router`, `PagesAPIViewSet`, `ImagesAPIViewSet`, `DocumentsAPIViewSet`)
  - `bakerydemo/urls.py` (`path('api/v2/', api_router.urls)`)
- **연계/의존 관계**: `F-DATA-001` (페이지·이미지 레코드 건수 및 공개 상태).

---

### F-DATA-001 — DB 데이터 정합성 (페이지 31건 · 이미지 37건 보존)
- **기능명**: 기존 SQLite DB(`bakerydemodb`) 페이지·이미지·도메인 모델 레코드 무결성 보존
- **목적**: Python 3.12 / Django 6 / Wagtail 8.1 마이그레이션 전후로 기존 `bakerydemodb`의 모든 콘텐츠(총 페이지 31건, 루트 제외 라이브 30건, 이미지 37건, 도메인별 페이지 건수 및 트리 구조)가 손실·손상 없이 유지됨을 보장한다.
- **사전 조건**: 기존 `bakerydemodb`(또는 동일 기준선 픽스처 `load_initial_data`)가 로드되어 있다.
- **입력**: ORM 모델 카운트·트리 무결성·필수 관계 조회
- **실행 행동**: `Page`, `Image`, `BlogPage`, `BreadPage`, `LocationPage`, `HomePage`, `GalleryPage`, `StandardPage`, `FormPage`, `Site`의 건수와 `Site.root_page` 연결을 검증한다.
- **기대 결과**:
  - `Page.objects.count() == 31` (루트 제외 라이브 `Page.objects.live().exclude(depth=1).count() == 30`)
  - `Image.objects.count() == 37`
  - `BlogPage`: 6건, `BreadPage`: 11건, `LocationPage`: 6건, `HomePage`: 1건, `GalleryPage`: 1건, `StandardPage`: 1건, `FormPage`: 1건
  - 기본 `Site`의 `root_page`가 `HomePage`를 가리키고 고아/손상 페이지가 없음
- **데이터 구축 흐름**:
  `초기 상태(기존 bakerydemodb / load_initial_data)` → `사전 데이터(마이그레이션 적용 상태)` → `입력(모델별 카운트·관계 조회)` → `기대 결과(정확한 건수 및 Site-Page 트리 정합성)`
- **커버리지 표**:
  | 구분 | 입력/조건 예시 | 기대 결과 | 선정 근거 |
  | --- | --- | --- | --- |
  | 정상값 | `Page`, `Image`, 도메인별 페이지 건수 조회 | 총 페이지 31, 라이브 30, 이미지 37, Blog 6 / Bread 11 / Location 6 | 핵심 데이터 보존 수치 계약 |
  | 경계값 | 루트 페이지(`depth=1`) 포함 vs 제외 건수 비교 | 포함 31건, 제외 30건 (차이 정확히 1) | Wagtail 트리 루트 경계 검증 |
  | 비정상/누락값 | `Site.objects.filter(is_default_site=True)` 누락 또는 `root_page` 미연결 여부 | 기본 사이트 1건 존재 및 `root_page.specific`이 `HomePage` | 마이그레이션 중 사이트/루트 깨짐 방지 |
- **관련 소스코드 경로**:
  - `bakerydemo/base/management/commands/load_initial_data.py`
  - `bakerydemo/base/fixtures/bakerydemo.json`
  - `bakerydemo/base/models.py`, `bakerydemo/blog/models.py`, `bakerydemo/breads/models.py`, `bakerydemo/locations/models.py`
- **연계/의존 관계**: 모든 프론트엔드 및 API 기능(`F-NAV-001`~`F-API-001`)의 데이터 기반.

---

## 2. Feature ID 및 계획된 Test ID 요약 표

| Feature ID | 도메인 | 기능 요약 | 계획된 Test ID | 테스트 유형 | 검증 핵심 |
| --- | --- | --- | --- | --- | --- |
| `F-NAV-001` | `NAV` | 홈 화면·상단 메뉴·모바일 토글·푸터 | `T-NAV-001-FUNC-001`, `T-NAV-001-REG-001` | `FUNC`, `REG` | `/`·`/about/` 200, 모바일 토글·메뉴·브레드크럼·404 |
| `F-BLOG-001` | `BLOG` | 블로그 정렬 및 태그 필터링 | `T-BLOG-001-FUNC-001`, `T-BLOG-001-REG-001` | `FUNC`, `REG` | `-date_published` 정렬, 유효/무효 태그 필터 및 302 |
| `F-BREAD-001` | `BREAD` | 빵 목록·상세 원산지/종류·페이지네이션 | `T-BREAD-001-FUNC-001`, `T-BREAD-001-REG-001` | `FUNC`, `REG` | `/breads/` 페이지네이션 폴백, 상세 원산지·종류 표시 |
| `F-LOC-001` | `LOC` | 매장 목록·상세 영업시간/영업 상태 | `T-LOC-001-FUNC-001`, `T-LOC-001-REG-001` | `FUNC`, `REG` | 제목순 목록, `is_open()` True/False 상태 문구 및 영업시간 |
| `F-PAGE-001` | `PAGE` | 갤러리 및 소개 페이지 | `T-PAGE-001-FUNC-001`, `T-PAGE-001-REG-001` | `FUNC`, `REG` | `/gallery/` 컬렉션 이미지 출력(빈 컬렉션 포함), `/about/` 렌더링 |
| `F-SEARCH-001` | `SEARCH` | 통합 검색 및 빈 검색어 처리 | `T-SEARCH-001-FUNC-001`, `T-SEARCH-001-INT-001` | `FUNC`, `INT` | `q=bread`·빈값·미매칭·잘못된 `page` 파라미터 처리 |
| `F-FORM-001` | `FORM` | 문의 폼 조회·제출·유효성 검증·감사 화면 | `T-FORM-001-FUNC-001`, `T-FORM-001-INT-001` | `FUNC`, `INT` | GET 필드 검증, 유효 POST 감사 화면/저장, 무효 POST 에러 |
| `F-API-001` | `API` | Wagtail v2 API 스키마 및 건수 | `T-API-001-INT-001`, `T-API-001-REG-001` | `INT`, `REG` | `/api/v2/pages/`(30)·`/api/v2/images/`(37) 스키마·페이지네이션·404 |
| `F-DATA-001` | `DATA` | DB 데이터 정합성(31 페이지·37 이미지) | `T-DATA-001-REG-001` | `REG` | 페이지 31/라이브 30/이미지 37 및 도메인별 건수·트리 정합성 |
