# 현대화 전후 비교 최종 리포트 (Before / After Report)

## 1. 요약
`bakerydemo` 레거시 애플리케이션(2022-04-11, 커밋 `64a1021` / 태그 `legacy-start`)을 **Python 3.12.16 / Django 6.0.11 / Wagtail 8.1.1**로 성공적으로 현대화했다.
`baseline-modernize` 태그로 동결된 17개 기준선 테스트를 **단 한 줄도 수정하지 않고 17/17 전량 통과**했으며, 실제 SQLite 데이터베이스(`bakerydemodb`)의 **31개 페이지(라이브 30개)와 37개 이미지**를 무손실 보존하고, Wagtail v2 API 응답은 **바이트 단위까지 원본과 완전히 일치**함을 실측 검증했다.

---

## 2. 런타임 · 핵심 지표 전후 비교

| 항목 | Before (`.venv`, `legacy-start`) | After (`.venv312`, 현재) | 변화 / 판정 |
| --- | --- | --- | --- |
| Python | `3.10.22` | `3.12.16` | +2 마이너 업그레이드 (PASS) |
| Django | `4.0.10` | `6.0.11` | +2 메이저 업그레이드 (PASS) |
| Wagtail | `2.16.3` | `8.1.1` | +6 메이저 업그레이드 (PASS) |
| `django-debug-toolbar` | `3.x` | `9.0.0` | 호환 업그레이드 (PASS) |
| `wagtailfontawesome` | `1.1.x` (`pkg_resources` 경고) | 제거 (Wagtail 내장 SVG 아이콘) | 경고 해소 (PASS) |
| `manage.py check` | `0 issues` (`pkg_resources` 경고 포함) | `System check identified no issues (0 silenced).` | 오류·패키지 경고 0건 (PASS) |
| `makemigrations --check --dry-run` | — | `No changes detected` | 모델-마이그레이션 완전 일치 (PASS) |
| 기준선 테스트 (`tests/`, 무수정) | **17 / 17 OK** (`14.432s`) | **17 / 17 OK** (`3.615s`) | 전량 통과, **약 4.0배 고속화** (PASS) |
| 매핑 검증 (`harness/check_mapping.py`) | `9 features, 17 tests (0 errors)` | `9 features, 17 tests (0 errors)` | 무결성 100% 유지 (PASS) |
| `git diff baseline-modernize -- tests/` | — | **0줄** | 테스트·스냅샷 무변경 증명 (PASS) |

---

## 3. 실제 DB (`bakerydemodb`) 데이터 보존 실측

| 지표 | Before (`.venv`) | After (`.venv312`, `migrate` + `update_index` 후) | 판정 |
| --- | --- | --- | --- |
| 전체 `Page` 건수 | `31` | `31` | 완전 일치 (PASS) |
| 루트 제외 라이브 `Page` 건수 | `30` | `30` | 완전 일치 (PASS) |
| 전체 `Image` 건수 | `37` | `37` | 완전 일치 (PASS) |
| `BlogPage` 건수 | `6` | `6` | 완전 일치 (PASS) |
| `BreadPage` 건수 | `11` | `11` | 완전 일치 (PASS) |
| `LocationPage` 건수 | `6` | `6` | 완전 일치 (PASS) |
| 검색 인덱스 (`update_index`) | `72 objects` | `72 objects` | 완전 일치 (PASS) |

---

## 4. 주요 10개 라이브 엔드포인트 전후 실측 (Django Test `Client`, `HTTP_HOST='localhost'`)

| 경로 | Before (`.venv`) | After (`.venv312`) | 비고 |
| --- | --- | --- | --- |
| `/` | `200` (`18762 bytes`) | `200` (`18662 bytes`) | `wagtailfontawesome` `<link>` 제거분 차이 |
| `/blog/` | `200` (`14797 bytes`) | `200` (`14673 bytes`) | 최신순 정렬 및 태그 정상 |
| `/breads/` | `200` (`17683 bytes`) | `200` (`17559 bytes`) | 목록·원산지·종류 정상 |
| `/locations/` | `200` (`10923 bytes`) | `200` (`10799 bytes`) | 목록·영업시간·영업 상태 정상 |
| `/gallery/` | `200` (`10008 bytes`) | `200` (`9884 bytes`) | 컬렉션 이미지 정상 |
| `/about/` | `200` (`8828 bytes`) | `200` (`8728 bytes`) | 표준 페이지 정상 |
| `/contact-us/` | `200` (`10183 bytes`) | `200` (`10135 bytes`) | 문의 폼 조회·제출 정상 |
| `/search/?q=bread` | `200` (`8955 bytes`) | `200` (`8476 bytes`) | 통합 검색 및 페이지네이션 정상 |
| `/api/v2/pages/` | `200` (`8800 bytes`, `total_count=30`) | `200` (`8800 bytes`, `total_count=30`) | **바이트 단위 100% 일치** |
| `/api/v2/images/` | `200` (`6805 bytes`, `total_count=37`) | `200` (`6805 bytes`, `total_count=37`) | **바이트 단위 100% 일치** |

---

## 5. 추적 매핑 및 보안 검수 요약
- **추적 매핑 (`harness/check_mapping.py`)**:
  - 실행 출력: `OK: 9 features, 17 tests validated (0 errors).`
  - 9개 Feature ID (`F-NAV-001`~`F-DATA-001`) ↔ 소스 파일 ↔ 17개 Test ID (`T-*-FUNC/INT/REG-001`) 전 항목 형식·유일성·파일/AST 실존 통과.
- **테스트·기준선 보호**:
  - `git diff baseline-modernize -- tests/` 출력 0줄 (`tests/` 및 `tests/expected/baseline.json` 무수정).
  - 원본 `.venv` 미수정 보존.
- **보안 및 위생 점검**:
  - 업그레이드 과정에서 신규 시크릿/토큰/개인정보 하드코딩 없음.
  - 임시 테스트 미디어 디렉터리는 `tempfile.TemporaryDirectory`로 격리되어 `bakerydemo/media/` 오염 없음.
  - 프로덕션 배포 시 `bakerydemo/settings/production.py`가 환경변수(`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_SECURE_SSL_REDIRECT`)를 통해 운영 보안 설정을 주입하도록 유지됨.

---

## 6. Git 커밋 이력 및 태그
```text
f6aaaf0 (HEAD -> main, origin/main) 6단계(Phase B): 픽스처 보정 · 신규 마이그레이션 · 실 DB 업그레이드 및 전체 회귀(17/17) 통과
eaca0cd 5단계(Phase A): Python 3.12 · Django 6 · Wagtail 8.1 핵심 코드 및 설정 업그레이드
31c10aa 4단계: 코드 기반 갭 분석(notes/gap.md) 및 순차 업그레이드 로드맵(notes/ROADMAP.md) 수립
d6d69bc (tag: baseline-modernize) 3단계: 기준선 기능 중심 테스트(17건) 및 매핑 검증 하네스 구축
08bef79 2단계: 기능 중심 체크리스트(FEATURE_CHECKLIST.md) 및 테스트 표준(TEST_STANDARDS.md) 설계
2057101 1단계: 하네스 및 프로젝트 공통 컨벤션(CLAUDE.md · 스킬 · CONTRACT) 구축
e6ce35a (tag: legacy-start) 레거시 시작: bakerydemo 64a1021(2022-04-11) 원본 그대로
```
_(Stage 7 최종 리포트 커밋 직전 기준)_
