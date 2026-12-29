from django.contrib.auth.models import User
from django.test import TestCase

from engagement.models import Rating, SavedPlace
from places.models import Place


class ManageOwnPlaceTests(TestCase):
    def setUp(self) -> None:
        self.owner = User.objects.create_user("owner", "owner@example.com")
        self.other = User.objects.create_user("other", "other@example.com")
        self.place = Place.objects.create(
            name="Old", address="Floriańska 1", latitude=50.064, longitude=19.94, created_by=self.owner)
        self.edit = f"/places/{self.place.pk}/edit/"
        self.delete = f"/places/{self.place.pk}/delete/"

    def payload(self, **over: str) -> dict[str, str]:
        return {"name": "New", "address": "Floriańska 2", "latitude": "50.065",
                "longitude": "19.941", "instagram_url": "", **over}

    def test_owner_edits_place(self) -> None:
        self.client.force_login(self.owner)
        response = self.client.post(self.edit, self.payload())
        self.assertRedirects(response, f"/places/{self.place.pk}/")
        self.place.refresh_from_db()
        self.assertEqual((self.place.name, self.place.created_by), ("New", self.owner))

    def test_invalid_edit_keeps_saved_place(self) -> None:
        self.client.force_login(self.owner)
        response = self.client.post(self.edit, self.payload(latitude="52.23"))
        self.assertContains(response, "Place must be in Kraków.")
        self.place.refresh_from_db()
        self.assertEqual(self.place.name, "Old")

    def test_owner_deletes_after_confirmation(self) -> None:
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.delete).status_code, 200)
        self.assertTrue(Place.objects.filter(pk=self.place.pk).exists())
        self.assertRedirects(self.client.post(self.delete), "/")
        self.assertFalse(Place.objects.filter(pk=self.place.pk).exists())

    def test_non_owner_gets_403(self) -> None:
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.edit, self.payload()).status_code, 403)
        self.assertEqual(self.client.post(self.delete).status_code, 403)
        self.place.refresh_from_db()
        self.assertEqual(self.place.name, "Old")

    def test_anonymous_goes_to_login(self) -> None:
        for url in (self.edit, self.delete):
            self.assertIn("/accounts/login/?next=", self.client.post(url)["Location"])

    def test_seeded_place_has_no_owner(self) -> None:
        Place.objects.filter(pk=self.place.pk).update(created_by=None)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.edit).status_code, 403)

    def test_delete_refused_when_others_rated_or_saved(self) -> None:
        self.client.force_login(self.owner)
        rating = Rating.objects.create(user=self.other, place=self.place, value=5)
        self.assertEqual(self.client.post(self.delete).status_code, 409)
        rating.delete()
        SavedPlace.objects.create(user=self.other, place=self.place)
        self.assertEqual(self.client.post(self.delete).status_code, 409)
        self.assertTrue(Place.objects.filter(pk=self.place.pk).exists())

    def test_own_rating_does_not_block_delete(self) -> None:
        Rating.objects.create(user=self.owner, place=self.place, value=5)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(self.delete).status_code, 302)

    def test_detail_links_only_for_owner(self) -> None:
        url = f"/places/{self.place.pk}/"
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(url), self.edit)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(url), self.edit)
        self.assertContains(self.client.get(url), self.delete)
