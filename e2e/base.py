"""Browser test base: Playwright driving Django's live test server."""

import os
from typing import ClassVar
from unittest import mock

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from playwright.sync_api import Browser, Page, sync_playwright

from places.models import FoodType

# From places/migrations/0002_default_food_types.py; this test class flushes the database, migration data included.
FOOD_TYPES = {"sweet": "Sweet breakfast", "vegan": "Vegan", "vegetarian": "Vegetarian"}


class BrowserTestCase(StaticLiveServerTestCase):
    browser: ClassVar[Browser]
    page: Page

    @classmethod
    def setUpClass(cls) -> None:
        # Sync Playwright runs an asyncio loop in this thread, where Django would refuse ORM calls.
        env = mock.patch.dict(os.environ, {"DJANGO_ALLOW_ASYNC_UNSAFE": "true"})
        env.start()
        cls.addClassCleanup(env.stop)
        super().setUpClass()
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        # E2E_BROWSER_CHANNEL=chrome uses an installed Chrome instead of Playwright's Chromium.
        cls.browser = playwright.chromium.launch(channel=os.environ.get("E2E_BROWSER_CHANNEL") or None)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self) -> None:
        for slug, name in FOOD_TYPES.items():
            FoodType.objects.get_or_create(slug=slug, defaults={"name": name})
        context = self.browser.new_context()
        self.addCleanup(context.close)
        # Do not load OSM's volunteer-run tile servers from tests.
        context.route("https://tile.openstreetmap.org/**", lambda route: route.abort())
        self.page = context.new_page()
