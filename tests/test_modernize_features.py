from datetime import datetime
from unittest.mock import patch

from django.utils.html import strip_tags

from bakerydemo.base.models import FormPage, GalleryPage, HomePage, StandardPage
from bakerydemo.blog.models import BlogPage
from bakerydemo.breads.models import BreadPage
from bakerydemo.locations.models import LocationPage
from tests.helpers import (
    BakerydemoBaseTestCase,
    get_collection_model,
    get_form_submission_model,
    get_image_model,
    get_json,
    get_page_model,
    get_site_model,
    make_contact_form_payload,
)


class NavigationFeatureTests(BakerydemoBaseTestCase):
    """F-NAV-001: 홈 화면 및 상단 내비게이션 / 모바일 메뉴 토글"""

    def test_home_navigation_and_mobile_toggle(self):
        """T-NAV-001-FUNC-001 (F-NAV-001): 홈 화면·상단 메뉴·모바일 토글·푸터 렌더링."""
        # Given: 초기 데이터가 적재된 사이트 루트 HomePage가 존재한다.
        # When: 사용자가 홈(`/`)에 접속한다.
        response = self.client.get("/")
        html = response.content.decode("utf-8")

        # Then: 200 응답과 브랜드 로고, 모바일 토글 버튼, 주요 상단 메뉴, 푸터가 표시된다.
        self.assertEqual(response.status_code, 200)
        expected_fragments = [
            ("brand_logo", "The Wagtail Bakery"),
            ("mobile_toggle_class", 'class="navbar-toggle collapsed"'),
            ("mobile_toggle_target", 'data-target="#main-navigation"'),
            ("mobile_toggle_aria", 'aria-label="Mobile menu"'),
            ("main_nav_container", 'id="main-navigation"'),
            ("nav_breads", 'href="/breads/"'),
            ("nav_locations", 'href="/locations/"'),
            ("nav_blog", 'href="/blog/"'),
            ("nav_gallery", 'href="/gallery/"'),
            ("nav_about", 'href="/about/"'),
            ("nav_contact", 'href="/contact-us/"'),
        ]
        for label, fragment in expected_fragments:
            with self.subTest(fragment=label):
                self.assertIn(fragment, html)

    def test_navigation_breadcrumbs_and_not_found_boundary(self):
        """T-NAV-001-REG-001 (F-NAV-001): 하위 페이지 브레드크럼 경계 및 미존재 경로 404."""
        # Given: 루트 홈(`/`, depth=2)과 하위 페이지(`/about/`, depth=3)가 존재한다.
        cases = [
            ("home_no_404", "/", 200),
            ("about_subpage", "/about/", 200),
            ("missing_route", "/nonexistent-page-xyz/", 404),
        ]
        # When & Then: 각 경로에 대해 기대 HTTP 상태와 하위 페이지 브레드크럼 노출을 검증한다.
        for label, url, expected_status in cases:
            with self.subTest(case=label, url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, expected_status)
                if url == "/about/":
                    html = response.content.decode("utf-8")
                    self.assertIn("breadcrumb", html.lower())


class BlogFeatureTests(BakerydemoBaseTestCase):
    """F-BLOG-001: 블로그 목록 정렬 순서 및 태그 필터링"""

    def test_blog_index_ordering_by_date_published_desc(self):
        """T-BLOG-001-FUNC-001 (F-BLOG-001): 블로그 목록이 발행일 내림차순으로 정렬된다."""
        # Given: 기준선에 정의된 6건의 공개 BlogPage가 존재한다.
        expected_order = self.baseline["blog"]["ordered_titles"]

        # When: 사용자가 `/blog/` 목록 페이지를 조회한다.
        response = self.client.get("/blog/")
        html = response.content.decode("utf-8")

        # Then: HTTP 200이며 모든 글 제목이 발행일 내림차순으로 배치된다.
        self.assertEqual(response.status_code, 200)
        positions = [html.find(title) for title in expected_order]
        for title, pos in zip(expected_order, positions):
            with self.subTest(title=title):
                self.assertGreaterEqual(pos, 0, f"Missing blog title: {title}")
        self.assertEqual(positions, sorted(positions))

    def test_blog_tag_filtering_and_unknown_tag_redirect(self):
        """T-BLOG-001-REG-001 (F-BLOG-001): 유효/경계/미존재 태그 필터링 동작 검증."""
        # Given: yeast(3건), dessert(1건) 태그와 존재하지 않는 태그 슬러그가 있다.
        yeast_titles = self.baseline["blog"]["yeast_tag_titles"]
        cases = [
            ("valid_multi_tag", "/blog/tags/yeast/", 200, yeast_titles, ["Desserts with Benefits"]),
            ("single_post_tag", "/blog/tags/dessert/", 200, ["Desserts with Benefits"], ["Tracking Wild Yeast"]),
            ("unknown_tag_redirect", "/blog/tags/nonexistent-tag-xyz/", 302, [], []),
            ("empty_tag_redirect", "/blog/tags/", 302, [], []),
        ]

        # When & Then: 각 태그 경로의 상태 코드, 포함/제외 글 또는 리다이렉트 대상을 검증한다.
        for label, url, expected_status, must_include, must_exclude in cases:
            with self.subTest(case=label, url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, expected_status)
                if expected_status == 200:
                    html = response.content.decode("utf-8")
                    for title in must_include:
                        self.assertIn(title, html)
                    for title in must_exclude:
                        self.assertNotIn(title, html)
                elif expected_status == 302:
                    self.assertTrue(response["Location"].endswith("/blog/"))


class BreadFeatureTests(BakerydemoBaseTestCase):
    """F-BREAD-001: 빵 목록 및 상세의 원산지·종류 표시"""

    def test_bread_index_and_detail_origin_and_type(self):
        """T-BREAD-001-FUNC-001 (F-BREAD-001): 빵 목록 및 상세의 원산지·종류 표시."""
        # Given: 기준선 샘플 빵(Anadama)과 11건의 BreadPage가 존재한다.
        sample = self.baseline["bread_sample"]

        # When: 사용자가 `/breads/` 목록과 샘플 빵 상세 페이지를 조회한다.
        index_res = self.client.get("/breads/")
        detail_res = self.client.get(sample["url"])
        detail_html = detail_res.content.decode("utf-8")

        # Then: 목록·상세 모두 200이며 상세에 제목·원산지·빵 종류가 표시된다.
        self.assertEqual(index_res.status_code, 200)
        self.assertIn(sample["title"], index_res.content.decode("utf-8"))
        self.assertEqual(detail_res.status_code, 200)
        self.assertIn(sample["title"], detail_html)
        self.assertIn(sample["origin"], detail_html)
        self.assertIn(sample["bread_type"], detail_html)

    def test_bread_pagination_and_missing_slug_boundaries(self):
        """T-BREAD-001-REG-001 (F-BREAD-001): 페이지네이션 경계값 및 미존재 슬러그 404."""
        # Given: BreadsIndexPage는 12건 단위 페이지네이션 및 예외 폴백을 수행한다.
        cases = [
            ("first_page", "/breads/?page=1", 200),
            ("overflow_page_fallback", "/breads/?page=999", 200),
            ("non_integer_page_fallback", "/breads/?page=invalid", 200),
            ("nonexistent_bread_slug", "/breads/no-such-bread-xyz/", 404),
        ]

        # When & Then: 각 경계/비정상 요청이 500 없이 기대 상태 코드를 반환한다.
        for label, url, expected_status in cases:
            with self.subTest(case=label, url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, expected_status)


class LocationFeatureTests(BakerydemoBaseTestCase):
    """F-LOC-001: 매장 목록 및 상세의 영업시간·영업 상태 문구"""

    def test_locations_index_and_detail_operating_hours(self):
        """T-LOC-001-FUNC-001 (F-LOC-001): 매장 목록 및 상세의 주소·영업시간 표시."""
        # Given: 기준선 샘플 매장(`/locations/new-york/`, Hof)과 6개 매장이 존재한다.
        sample = self.baseline["location_sample"]

        # When: 사용자가 `/locations/`와 샘플 매장 상세를 조회한다.
        index_res = self.client.get("/locations/")
        detail_res = self.client.get(sample["url"])
        detail_html = detail_res.content.decode("utf-8")

        # Then: 목록·상세 모두 200이며 상세에 매장명·주소·영업시간 섹션이 표시된다.
        self.assertEqual(index_res.status_code, 200)
        self.assertIn(sample["title"], index_res.content.decode("utf-8"))
        self.assertEqual(detail_res.status_code, 200)
        self.assertIn(sample["title"], detail_html)
        self.assertIn(sample["address_first_line"], detail_html)
        self.assertIn("Opening hours", detail_html)

    def test_location_open_closed_status_and_missing_store(self):
        """T-LOC-001-REG-001 (F-LOC-001): 영업 중/마감 상태 문구 분기 및 미존재 매장 404."""
        # Given: 샘플 매장 Hof는 월요일(MON) 08:00~18:00 영업한다.
        sample_url = self.baseline["location_sample"]["url"]
        time_cases = [
            ("open_monday_morning", datetime(2024, 1, 1, 10, 0, 0), "This location is currently open"),
            ("closed_monday_late_night", datetime(2024, 1, 1, 23, 30, 0), "Sorry, this location is currently closed"),
        ]

        # When & Then: 기준 시각을 고정해 영업 중/마감 문구 분기를 검증한다.
        for label, fake_now, expected_text in time_cases:
            with self.subTest(case=label, now=fake_now.isoformat()):
                with patch("bakerydemo.locations.models.datetime") as mock_dt:
                    mock_dt.now.return_value = fake_now
                    response = self.client.get(sample_url)
                self.assertEqual(response.status_code, 200)
                self.assertIn(expected_text, response.content.decode("utf-8"))

        # And: 존재하지 않는 매장 경로는 404를 반환한다.
        with self.subTest(case="unknown_location"):
            self.assertEqual(self.client.get("/locations/unknown-store-xyz/").status_code, 404)


class StandardAndGalleryPageFeatureTests(BakerydemoBaseTestCase):
    """F-PAGE-001: 갤러리 및 소개 페이지 표시"""

    def test_gallery_and_about_pages_render(self):
        """T-PAGE-001-FUNC-001 (F-PAGE-001): `/gallery/` 이미지 목록 및 `/about/` 본문 표시."""
        # Given: 초기 데이터에 GalleryPage(`/gallery/`)와 StandardPage(`/about/`)가 존재한다.
        # When: 두 페이지를 각각 조회한다.
        gallery_res = self.client.get("/gallery/")
        about_res = self.client.get("/about/")

        # Then: 모두 200이며 갤러리에는 이미지 태그가, 소개 페이지에는 본문이 렌더링된다.
        self.assertEqual(gallery_res.status_code, 200)
        self.assertIn("<img", gallery_res.content.decode("utf-8"))
        self.assertEqual(about_res.status_code, 200)
        self.assertIn("About", about_res.content.decode("utf-8"))

    def test_gallery_empty_and_null_collection_boundaries(self):
        """T-PAGE-001-REG-001 (F-PAGE-001): 빈 컬렉션 및 collection=None 경계 안전 렌더링."""
        # Given: 기존 GalleryPage와 이미지가 없는 빈 Collection을 준비한다.
        Collection = get_collection_model()
        root_collection = Collection.get_first_root_node()
        empty_collection = root_collection.add_child(name="Empty Test Collection")
        gallery_page = GalleryPage.objects.first()

        cases = [
            ("empty_collection", empty_collection),
            ("null_collection", None),
        ]

        # When & Then: 컬렉션이 비었거나 None이어도 `/gallery/`가 200으로 안전 렌더링된다.
        for label, collection in cases:
            with self.subTest(case=label):
                gallery_page.collection = collection
                gallery_page.save()
                response = self.client.get("/gallery/")
                self.assertEqual(response.status_code, 200)


class SearchFeatureTests(BakerydemoBaseTestCase):
    """F-SEARCH-001: 통합 검색 — 글·빵·매장 검색 및 빈 검색어 처리"""

    def test_search_normal_empty_and_nonexistent_queries(self):
        """T-SEARCH-001-FUNC-001 (F-SEARCH-001): 정상·빈값·미매칭 검색어 처리."""
        # Given: `load_initial_data`로 검색 인덱스가 구축되어 있다.
        cases = [
            ("normal_bread_query", "/search/?q=bread", 200, True),
            ("empty_query", "/search/?q=", 200, False),
            ("missing_q_param", "/search/", 200, False),
            ("nonexistent_keyword", "/search/?q=zzzznonexistent999", 200, False),
        ]

        # When & Then: 각 쿼리에 대해 200 상태와 결과 유무 계약을 검증한다.
        for label, url, expected_status, expect_results in cases:
            with self.subTest(case=label, url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, expected_status)
                results = response.context["search_results"]
                if expect_results:
                    self.assertGreater(len(results), 0)
                else:
                    self.assertEqual(len(results), 0)

    def test_search_pagination_boundaries_and_cross_domain_hits(self):
        """T-SEARCH-001-INT-001 (F-SEARCH-001): 페이지네이션 경계 폴백 및 다중 도메인 검색."""
        # Given: BlogPage, BreadPage, LocationPage가 검색 인덱스에 등록되어 있다.
        cases = [
            ("invalid_page_param", "/search/?q=bread&page=abc", 200),
            ("overflow_page_param", "/search/?q=bread&page=999", 200),
        ]

        # When & Then: 잘못된/범위 초과 page 파라미터도 500 없이 200으로 폴백한다.
        for label, url, expected_status in cases:
            with self.subTest(case=label, url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, expected_status)
                self.assertGreater(len(response.context["search_results"]), 0)


class ContactFormFeatureTests(BakerydemoBaseTestCase):
    """F-FORM-001: 문의 폼 조회·제출·유효성 검증 및 감사 화면"""

    def test_contact_form_get_renders_required_fields(self):
        """T-FORM-001-FUNC-001 (F-FORM-001): `/contact-us/` GET 시 5개 필수 입력 필드 렌더링."""
        # Given: `/contact-us/`에 5개 필수 FormField를 가진 FormPage가 공개되어 있다.
        # When: 사용자가 `/contact-us/`를 GET 조회한다.
        response = self.client.get("/contact-us/")
        html = response.content.decode("utf-8")

        # Then: 200 응답과 5개 필수 입력 필드(`name="..."`)가 포함된다.
        self.assertEqual(response.status_code, 200)
        for field_name in ("subject", "your_name", "your_email", "purpose", "body"):
            with self.subTest(field=field_name):
                self.assertIn(f'name="{field_name}"', html)

    def test_contact_form_submission_and_validation_boundaries(self):
        """T-FORM-001-INT-001 (F-FORM-001): 유효 제출 감사 화면·저장 및 무효 제출 검증 오류."""
        # Given: 초기 FormSubmission 건수와 FormPage의 thank_you_text를 확인한다.
        FormSubmission = get_form_submission_model()
        form_page = FormPage.objects.first()
        thank_you_snippet = strip_tags(form_page.thank_you_text).strip()[:20]

        # When: 무효 페이로드들로 POST 제출한다.
        invalid_cases = [
            ("empty_payload", {}),
            ("invalid_email", make_contact_form_payload(your_email="not-an-email")),
            ("missing_body", make_contact_form_payload(body="")),
        ]
        for label, payload in invalid_cases:
            with self.subTest(case=label):
                before_count = FormSubmission.objects.count()
                res = self.client.post("/contact-us/", data=payload)
                self.assertEqual(res.status_code, 200)
                self.assertEqual(FormSubmission.objects.count(), before_count)
                self.assertTrue(res.context["form"].errors)

        # When: 유효 페이로드로 POST 제출한다.
        with self.subTest(case="valid_submission"):
            before_count = FormSubmission.objects.count()
            res = self.client.post("/contact-us/", data=make_contact_form_payload(purpose="Comment"))
            html = res.content.decode("utf-8")
            # Then: 200 감사 화면이 렌더링되고 FormSubmission이 1건 저장된다.
            self.assertEqual(res.status_code, 200)
            self.assertEqual(FormSubmission.objects.count(), before_count + 1)
            self.assertIn("form-page-thanks", html)
            if thank_you_snippet:
                self.assertIn(thank_you_snippet, strip_tags(html))


class ApiV2FeatureTests(BakerydemoBaseTestCase):
    """F-API-001: 외부 연동 API v2 `/api/v2/pages/` 및 `/api/v2/images/` 스키마·건수"""

    def test_api_v2_pages_and_images_schema_and_counts(self):
        """T-API-001-INT-001 (F-API-001): `/api/v2/pages/`(30)·`/api/v2/images/`(37) 계약 검증."""
        # Given: 기준선 JSON에 기록된 API v2 메타·항목 키 및 건수가 있다.
        endpoints = [
            ("pages", "/api/v2/pages/", self.baseline["api_v2"]["pages"]),
            ("images", "/api/v2/images/", self.baseline["api_v2"]["images"]),
        ]

        # When & Then: 각 엔드포인트가 200 JSON과 동일한 건수·키·상위 제목을 반환한다.
        for label, url, expected in endpoints:
            with self.subTest(endpoint=label):
                status_code, response, data = get_json(self.client, url)
                self.assertEqual(status_code, 200)
                self.assertIn("application/json", response["Content-Type"])
                self.assertEqual(sorted(data["meta"].keys()), expected["meta_keys"])
                self.assertEqual(data["meta"]["total_count"], expected["total_count"])
                self.assertGreater(len(data["items"]), 0)
                self.assertEqual(sorted(data["items"][0].keys()), expected["item_keys"])
                self.assertEqual(
                    [item["title"] for item in data["items"][:5]],
                    expected["first_five_titles"],
                )

    def test_api_v2_pagination_and_not_found_boundaries(self):
        """T-API-001-REG-001 (F-API-001): API v2 페이지네이션 경계 및 미존재 ID 404."""
        # Given: 라이브 페이지 30건이 API로 노출되고 있다.
        cases = [
            ("limit_1_offset_0", "/api/v2/pages/?limit=1&offset=0", 200, 1),
            ("offset_at_end", "/api/v2/pages/?limit=5&offset=30", 200, 0),
            ("missing_page_id", "/api/v2/pages/999999/", 404, None),
            ("missing_image_id", "/api/v2/images/999999/", 404, None),
        ]

        # When & Then: 각 경계/오류 요청이 기대 상태 코드와 항목 수를 반환한다.
        for label, url, expected_status, expected_len in cases:
            with self.subTest(case=label, url=url):
                status_code, _, data = get_json(self.client, url)
                self.assertEqual(status_code, expected_status)
                if expected_len is not None:
                    self.assertEqual(len(data["items"]), expected_len)
                    self.assertEqual(data["meta"]["total_count"], 30)


class DataIntegrityFeatureTests(BakerydemoBaseTestCase):
    """F-DATA-001: DB 데이터 정합성 — 페이지 31건 · 이미지 37건 보존"""

    def test_db_counts_and_site_root_integrity(self):
        """T-DATA-001-REG-001 (F-DATA-001): 페이지 31건·라이브 30건·이미지 37건 및 도메인별 건수·Site 루트 보존."""
        # Given: 초기 데이터가 적재된 DB와 기준선 기대 건수가 존재한다.
        Page = get_page_model()
        Image = get_image_model()
        Site = get_site_model()
        expected = self.baseline["db_counts"]

        # When: ORM으로 전체/라이브 페이지, 이미지, 도메인 모델 건수와 기본 Site를 조회한다.
        actual_counts = {
            "total_pages": Page.objects.count(),
            "live_pages_excluding_root": Page.objects.live().exclude(depth=1).count(),
            "total_images": Image.objects.count(),
            "blog_pages": BlogPage.objects.count(),
            "bread_pages": BreadPage.objects.count(),
            "location_pages": LocationPage.objects.count(),
        }

        # Then: 모든 건수가 기준선과 정확히 일치하고 기본 Site의 root_page가 HomePage다.
        for metric, expected_value in expected.items():
            with self.subTest(metric=metric):
                self.assertEqual(actual_counts[metric], expected_value)

        self.assertEqual(HomePage.objects.count(), 1)
        self.assertEqual(GalleryPage.objects.count(), 1)
        self.assertEqual(StandardPage.objects.count(), 1)
        self.assertEqual(FormPage.objects.count(), 1)

        default_site = Site.objects.get(is_default_site=True)
        self.assertIsInstance(default_site.root_page.specific, HomePage)
