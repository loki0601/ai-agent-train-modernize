import io
import json
import tempfile
from pathlib import Path

from django.apps import apps
from django.core.management import call_command
from django.test import Client, TestCase, override_settings


BASELINE_PATH = Path(__file__).resolve().parent / "expected" / "baseline.json"


def load_baseline():
    """Load frozen baseline expectations from tests/expected/baseline.json."""
    with BASELINE_PATH.open("r", encoding="utf-8") as fp:
        return json.load(fp)


def get_page_model():
    """Return Wagtail Page model without importing wagtail.core directly."""
    return apps.get_model("wagtailcore", "Page")


def get_site_model():
    """Return Wagtail Site model without importing wagtail.core directly."""
    return apps.get_model("wagtailcore", "Site")


def get_collection_model():
    """Return Wagtail Collection model without importing wagtail.core directly."""
    return apps.get_model("wagtailcore", "Collection")


def get_image_model():
    """Return Wagtail Image model without importing wagtail.core directly."""
    return apps.get_model("wagtailimages", "Image")


def get_form_submission_model():
    """Return Wagtail FormSubmission model without importing wagtail.contrib.forms directly."""
    return apps.get_model("wagtailforms", "FormSubmission")


def make_contact_form_payload(**overrides):
    """Build a valid contact form payload with optional field overrides."""
    payload = {
        "subject": "Modernize Inquiry",
        "your_name": "Bakery Tester",
        "your_email": "tester@example.com",
        "purpose": "Question",
        "body": "Checking contact form submission behavior.",
    }
    payload.update(overrides)
    return payload


def get_json(client, url):
    """Issue a GET request and return (status_code, parsed_json_or_None)."""
    response = client.get(url)
    try:
        data = json.loads(response.content.decode("utf-8"))
    except ValueError:
        data = None
    return response.status_code, response, data


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class BakerydemoBaseTestCase(TestCase):
    """Common test fixture loading bakerydemo initial data once per test class."""

    @classmethod
    def setUpClass(cls):
        cls._temp_media_dir = tempfile.TemporaryDirectory(prefix="bakerydemo_test_media_")
        cls._media_override = override_settings(MEDIA_ROOT=cls._temp_media_dir.name)
        cls._media_override.enable()
        try:
            super().setUpClass()
        except Exception:
            cls._media_override.disable()
            cls._temp_media_dir.cleanup()
            raise

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls._media_override.disable()
            cls._temp_media_dir.cleanup()

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.baseline = load_baseline()
        stdout_buf = io.StringIO()
        call_command("load_initial_data", stdout=stdout_buf)

    def setUp(self):
        super().setUp()
        self.client = Client(HTTP_HOST="localhost")
