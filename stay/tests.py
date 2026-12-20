from datetime import date, timedelta
from django.test import TestCase
from django.urls import reverse
from django.contrib.staticfiles import finders
from .models import ContactMessage, ReservationRequest


class PublicPagesTests(TestCase):
    def test_primary_pages_render(self):
        for route in ("home", "rooms", "experiences", "dining", "about", "location", "contact"):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertEqual(response.status_code, 200)

    def test_tag_manager_is_in_shared_site_template(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "GTM-MRRHVJG7")
        self.assertContains(response, "googletagmanager.com/gtm.js")
        self.assertContains(response, "googletagmanager.com/ns.html")

    def test_dining_page_lists_sample_meals_and_mwk_prices(self):
        response = self.client.get(reverse("dining"))
        self.assertEqual(response.status_code, 200)
        for heading in ("Breakfast", "Lunch", "Dinner", "Malawi porridge",
                        "Chambo grilled plate", "Jenda chicken stew"):
            self.assertContains(response, heading)
        for price in ("MWK 8,000", "MWK 19,500", "MWK 21,000"):
            self.assertContains(response, price)
        self.assertContains(response, "Illustrative")
        photo_routes = (
            "/static/images/menu/lake-eggs.jpg",
            "/static/images/menu/malawi-porridge.jpg",
            "/static/images/menu/plateau-french-toast.jpg",
            "/static/images/menu/chambo-grilled.jpg",
            "/static/images/menu/chicken-maize-salad.jpg",
            "/static/images/menu/garden-nsima.jpg",
            "/static/images/menu/beef-masala.jpg",
            "/static/images/menu/jenda-chicken-stew.jpg",
            "/static/images/menu/forest-mushroom-curry.jpg",
        )
        for photo_route in photo_routes:
            with self.subTest(photo_route=photo_route):
                self.assertContains(response, photo_route)
                relative_route = photo_route.removeprefix("/static/")
                self.assertIsNotNone(finders.find(relative_route))
        self.assertNotContains(response, "Illustration")

    def test_room_listing_filters_by_price_bed_view_and_capacity(self):
        response = self.client.get(reverse("rooms"), {
            "price": "under-100000", "bed": "King bed", "view": "Forest view", "guests": "2",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Canopy Room")
        self.assertNotContains(response, "Ridge Cottage")
        ridge = self.client.get(reverse("rooms"), {"view": "Ridge view", "guests": "4"})
        self.assertContains(ridge, "Ridge Cottage")
        self.assertNotContains(ridge, "Sunset Suite")

    def test_room_detail_uses_slug(self):
        response = self.client.get(reverse("room_detail", args=["canopy-room"]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Canopy Room")
        self.assertEqual(self.client.get("/rooms/not-a-room/").status_code, 404)


class ReservationFlowTests(TestCase):
    def setUp(self):
        self.start = date.today() + timedelta(days=14)
        self.end = self.start + timedelta(days=2)

    def test_reservation_bars_keep_browse_link_without_duplicate_logo(self):
        dates = self.client.get(reverse("reservation_dates"))
        self.assertContains(dates, "← Browse rooms")
        self.assertNotContains(dates, "brand-link-inverse")
        self.assertNotContains(dates, "logo-white")

        self.client.post(reverse("reservation_dates"), {
            "check_in": self.start, "check_out": self.end,
            "room": "ridge-cottage", "guests": 2,
        })
        details = self.client.get(reverse("reservation_details"))
        self.assertContains(details, "← Browse rooms")
        self.assertNotContains(details, "brand-link-inverse")
        self.assertNotContains(details, "logo-white")

        self.client.post(reverse("reservation_details"), {
            "name": "Amina Guest", "email": "amina@example.test",
            "phone": "", "notes": "",
        })
        review = self.client.get(reverse("reservation_review"))
        self.assertContains(review, "← Browse rooms")
        self.assertNotContains(review, "brand-link-inverse")
        self.assertNotContains(review, "logo-white")

        saved = self.client.post(reverse("reservation_review"))
        confirmation = self.client.get(saved.url)
        for response in (confirmation,):
            self.assertContains(response, "← Browse rooms")
            self.assertNotContains(response, "brand-link-inverse")
            self.assertNotContains(response, "logo-white")

    def test_guest_capacity_and_date_rules_are_validated(self):
        url = reverse("reservation_dates")
        too_many = self.client.post(url, {
            "check_in": self.start, "check_out": self.end, "room": "canopy-room", "guests": 3,
        })
        self.assertEqual(too_many.status_code, 200)
        self.assertContains(too_many, "accommodates up to 2 guests")
        invalid_dates = self.client.post(url, {
            "check_in": self.end, "check_out": self.start, "room": "ridge-cottage", "guests": 2,
        })
        self.assertContains(invalid_dates, "Check-out must be after check-in.")
        past_dates = self.client.post(url, {
            "check_in": date.today() - timedelta(days=1), "check_out": self.start,
            "room": "ridge-cottage", "guests": 2,
        })
        self.assertContains(past_dates, "Choose today or a future check-in date.")

    def test_complete_request_is_saved_only_after_review(self):
        self.client.post(reverse("reservation_dates"), {
            "check_in": self.start, "check_out": self.end, "room": "ridge-cottage", "guests": 4,
        })
        self.client.post(reverse("reservation_details"), {
            "name": "Amina Guest", "email": "amina@example.test", "phone": "+265 99 000 0000", "notes": "Arriving in the afternoon",
        })
        self.assertEqual(ReservationRequest.objects.count(), 0)
        review = self.client.get(reverse("reservation_review"))
        self.assertContains(review, "not a confirmed stay")
        response = self.client.post(reverse("reservation_review"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ReservationRequest.objects.count(), 1)
        request = ReservationRequest.objects.get()
        self.assertEqual(request.room_slug, "ridge-cottage")
        self.assertEqual(request.guests, 4)
        self.assertEqual(request.email, "amina@example.test")
        self.assertContains(self.client.get(response.url), request.reference)
        self.client.session.flush()
        self.assertEqual(self.client.get(response.url).status_code, 404)

    def test_details_cannot_be_opened_without_date_selection(self):
        self.assertRedirects(self.client.get(reverse("reservation_details")), reverse("reservation_dates"))


class ContactFormTests(TestCase):
    def test_contact_message_is_saved_and_success_state_is_clear(self):
        response = self.client.post(reverse("contact"), {
            "name": "Mwayi Guest", "email": "hello@example.test", "subject": "Arrival",
            "message": "Could you advise about the road?",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "has not been emailed")
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_contact_form_rejects_invalid_email(self):
        response = self.client.post(reverse("contact"), {
            "name": "Guest", "email": "not-an-email", "subject": "Arrival", "message": "Hello",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter a valid email address")
        self.assertEqual(ContactMessage.objects.count(), 0)
