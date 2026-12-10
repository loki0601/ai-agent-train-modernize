# 현대화 요청서 (Request)

## 1. 목표
`bakerydemo` 레거시 애플리케이션(커밋 `64a1021`, 2022-04-11, Python 3.10.22 / Django 4.0.10 / Wagtail 2.16.3)을 **Python 3.12 / Django 6 / Wagtail 8.1** 런타임(`.venv312`)으로 현대화한다.
현대화 과정과 완료 시점에 기존 사용자 기능, Wagtail v2 API 계약, 기존 SQLite 데이터베이스(`bakerydemodb`)의 데이터를 손실 없이 보존한다.

## 2. 보존해야 할 8가지 핵심 요구사항 (사용자 기능 · API · 데이터)
1. **홈 및 내비게이션 (`NAV`)**: `/` 홈 페이지 렌더링, 전역 상단 메뉴·브레드크럼·푸터 링크가 정상 동작한다.
2. **블로그 (`BLOG`)**: `/blog/` 블로그 목록, 개별 `BlogPage` 상세, 태그 필터링이 정상 렌더링된다.
3. **빵 카탈로그 (`BREAD`)**: `/breads/` 목록 및 개별 `BreadPage` 상세(원산지, 재료, 타입 정보 포함)가 정상 동작한다.
4. **매장 위치 (`LOC`)**: `/locations/` 목록 및 개별 `LocationPage` 상세(주소, 영업시간 등)가 정상 동작한다.
5. **갤러리 및 표준 페이지 (`PAGE`)**: `/gallery/` 이미지 갤러리와 `/about/` 표준 콘텐츠 페이지가 정상 렌더링된다.
6. **문의 폼 (`FORM`)**: `/contact-us/` Wagtail 폼 페이지 렌더링 및 정상 제출 흐름이 유지된다.
7. **사이트 검색 (`SEARCH`)**: `/search/?q=bread` 검색 질의에 대해 관련 페이지 결과를 반환한다.
8. **API 및 기존 DB 데이터 (`API`, `DATA`)**:
   - `/api/v2/pages/` 및 `/api/v2/images/` Wagtail v2 API가 HTTP 200과 기존 계약을 유지한다.
   - 기존 `bakerydemodb`의 데이터(**총 31개 페이지 / 루트 제외 라이브 30개**, **총 37개 이미지**, BlogPage 6 / BreadPage 11 / LocationPage 6)가 업그레이드 및 마이그레이션 후에도 손실 없이 보존된다.

## 3. 완료 기준 (Completion Criteria)
1. **타깃 런타임 정상 기동 및 정합성**: `.venv312/bin/python` (Python 3.12 / Django 6 / Wagtail 8.1) 환경에서 `manage.py check`가 오류 없이 통과하고 마이그레이션 상태가 일관되게 적용된다.
2. **동결된 기준선 테스트 전량 통과**: `baseline-modernize` 태그로 고정된 `tests/` 및 `tests/expected/`를 수정하지 않고 `.venv312/bin/python manage.py test` 전량 통과한다.
3. **추적 매핑 무결성 통과**: `harness/mapping.json`에 Feature ID ↔ 소스 파일 ↔ Test ID가 규약대로 등록되어 있으며 `harness/check_mapping.py`가 중복·형식 오류·깨진 참조 0건으로 통과한다.
4. **기존 DB·엔드포인트 보존 및 전후 리포트 완료**: 기존 `bakerydemodb`(31 페이지, 37 이미지) 기준 주요 10개 URL/API의 HTTP 200 응답을 실측 확인하고 `notes/report.md`에 전후 비교 증거를 기록한다.
