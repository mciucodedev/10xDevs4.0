from datetime import time

from django.contrib.auth.models import User
from django.test import tag
from django.utils import timezone
from playwright.sync_api import Route, expect

from e2e.base import BrowserTestCase
from engagement.models import Rating
from places.models import FoodType, OpeningInterval, Place

PASSWORD = "s3cret-Pass-99"


def make_place(name: str, food: str | None = None, open_all_week: bool = False) -> Place:
    place = Place.objects.create(
        name=name, address="Rynek 1", latitude=50.0614, longitude=19.9366,
        hours_verified_at=timezone.localdate() if open_all_week else None,
    )
    if food:
        place.food_types.set(FoodType.objects.filter(slug=food))
    if open_all_week:
        for day in range(7):
            # Closing at or before opening means "past midnight", so 00:00-00:00 is a full day.
            OpeningInterval.objects.create(place=place, weekday=day, opens=time(0), closes=time(0))
    return place


@tag("e2e")
class UserFlowTests(BrowserTestCase):
    def test_visitor_filters_map_and_opens_matching_place(self) -> None:
        """Risk R1 in context/foundation/test-plan.md."""
        make_place("Vegan Open", "vegan", open_all_week=True)
        make_place("Sweet Open", "sweet", open_all_week=True)
        closed = make_place("Vegan Closed", "vegan")
        # Verified today, so only the opening hours can exclude it: open solely three days from now.
        today = timezone.localdate()
        Place.objects.filter(pk=closed.pk).update(hours_verified_at=today)
        OpeningInterval.objects.create(
            place=closed, weekday=(today.weekday() + 3) % 7, opens=time(8), closes=time(14))
        results = self.page.locator("#results li")

        self.page.goto(self.live_server_url)
        expect(results).to_have_count(3)
        self.page.get_by_label("Open now").check()
        self.page.get_by_label("Vegan", exact=True).check()

        expect(results).to_have_count(1)
        expect(self.page.locator(".leaflet-marker-icon")).to_have_count(1)
        self.page.locator("#results").get_by_role("link", name="Vegan Open").click()
        expect(self.page.get_by_role("heading", name="Vegan Open")).to_be_visible()
        expect(self.page.get_by_text("Open now", exact=True)).to_be_visible()

    def test_late_response_does_not_replace_newer_results(self) -> None:
        """Risk R1: a slow answer to an earlier filter must not overwrite the current one."""
        make_place("Vegan Open", "vegan", open_all_week=True)
        make_place("Sweet Open", "sweet", open_all_week=True)
        held: list[Route] = []

        def hold_first_filter(route: Route) -> None:
            if "open_now=1" in route.request.url and "food=" not in route.request.url:
                held.append(route)
            else:
                route.continue_()

        self.page.route("**/api/places/**", hold_first_filter)
        results = self.page.locator("#results li")
        self.page.goto(self.live_server_url)
        expect(results).to_have_count(2)
        self.page.get_by_label("Open now").check()
        self.page.get_by_label("Vegan", exact=True).check()
        expect(results).to_have_count(1)

        with self.page.expect_response(lambda r: "food=" not in r.url and "open_now=1" in r.url) as late:
            held[0].continue_()
        late.value.finished()
        self.page.wait_for_timeout(200)  # give the page time to (wrongly) render it
        expect(results).to_have_count(1)
        expect(results).to_contain_text("Vegan Open")

    def test_no_match_shows_empty_state(self) -> None:
        make_place("Sweet", "sweet")
        self.page.goto(self.live_server_url)
        expect(self.page.locator("#results li")).to_have_count(1)
        self.page.get_by_label("Vegan", exact=True).check()

        expect(self.page.get_by_text("No places match these filters — try removing one.")).to_be_visible()
        expect(self.page.locator("#results li")).to_have_count(0)
        expect(self.page.locator(".leaflet-marker-icon")).to_have_count(0)

    def test_user_adds_edits_and_deletes_place(self) -> None:
        """Risk R6 in context/foundation/test-plan.md."""
        user = User.objects.create_user("ola", "ola@example.com", PASSWORD)
        for i in range(3):
            Rating.objects.create(user=user, place=make_place(f"Rated {i}"), value=4)
        page = self.page

        page.goto(f"{self.live_server_url}/accounts/login/")
        page.get_by_label("Username").fill("ola")
        page.get_by_label("Password").fill(PASSWORD)
        page.get_by_role("button", name="Log in").click()

        page.get_by_role("link", name="Add a place").click()
        page.get_by_label("Name").fill("My Cafe")
        page.get_by_label("Address").fill("Floriańska 1")
        page.get_by_label("Latitude").fill("50.064")
        page.get_by_label("Longitude").fill("19.94")
        page.get_by_role("button", name="Publish").click()
        expect(page.get_by_role("heading", name="My Cafe", exact=True)).to_be_visible()

        page.get_by_role("link", name="Edit", exact=True).click()
        page.get_by_label("Name").fill("My Cafe 2")
        page.get_by_role("button", name="Save changes").click()
        expect(page.get_by_role("heading", name="My Cafe 2", exact=True)).to_be_visible()

        page.get_by_role("link", name="Delete", exact=True).click()
        page.get_by_role("button", name="Delete permanently").click()
        expect(page.locator("#results li")).to_have_count(3)
        expect(page.locator("#results")).not_to_contain_text("My Cafe 2")
