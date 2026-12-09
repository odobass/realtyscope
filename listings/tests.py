import pandas as pd
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from . import cleaning
from .models import Listing


class CleaningTests(SimpleTestCase):
    """Pandas арқылы тазалау логикасын тексеру (дерекқорсыз)."""

    def test_valid_and_invalid_rows(self):
        raw = pd.DataFrame({
            "listing_code": ["LST-101", "LST-102", "LST-103", "LST-104", "LST-101"],
            "listed_at": [
                "2026-10-05 10:00:00",
                "қате уақыт",
                "2026-10-05 10:05:00",
                "2026-10-05 10:10:00",
                "2026-10-05 10:00:00",
            ],
            "district": ["esil", "esil", "unknown_district", "nura", "esil"],
            "kind": ["apartment", "apartment", "apartment", "house", "apartment"],
            "rooms": ["2", "2", "3", "-5", "2"],
            "price": ["35000000", "35000000", "40000000", "50000000", "35000000"],
        })
        clean, report = cleaning.clean_listings_df(raw)
        self.assertEqual(report["total"], 5)
        self.assertEqual(report["invalid_timestamp"], 1)
        self.assertEqual(report["invalid_category"], 1)
        self.assertEqual(report["invalid_numbers"], 1)
        self.assertEqual(report["duplicates"], 1)
        self.assertEqual(report["valid"], 1)

    def test_missing_columns(self):
        with self.assertRaises(ValueError):
            cleaning.clean_listings_df(pd.DataFrame({"listing_code": ["LST-101"]}))


class UploadTests(TestCase):
    CSV = (
        "listing_code,listed_at,district,kind,rooms,price,description\n"
        "LST-201,2026-10-05 10:00:00,esil,apartment,2,35000000,Жақсы пәтер\n"
        "LST-202,2026-10-05 10:05:00,nura,house,4,85000000,Кең үй\n"
        "LST-203,қате-күн,almaty,apartment,1,20000000,Қате жол\n"
    )

    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "admin", "a@example.com", "pass12345-test"
        )

    def test_requires_login(self):
        response = self.client.get(reverse("upload"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response["Location"])

    def test_valid_csv_is_imported_and_bad_rows_skipped(self):
        self.client.force_login(self.user)
        upload = SimpleUploadedFile("listings.csv", self.CSV.encode("utf-8"), content_type="text/csv")
        response = self.client.post(reverse("upload"), {"csv_file": upload})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Listing.objects.count(), 2)
        self.assertEqual(response.context["report"]["invalid_timestamp"], 1)
        self.assertEqual(response.context["report"]["saved"], 2)

    def test_rejects_non_csv_extension(self):
        self.client.force_login(self.user)
        upload = SimpleUploadedFile("listings.txt", b"hello", content_type="text/plain")
        response = self.client.post(reverse("upload"), {"csv_file": upload})
        self.assertEqual(Listing.objects.count(), 0)
        self.assertContains(response, "Тек .csv")

    def test_compare_session_workflow(self):
        obj = Listing.objects.first()
        if obj:
            self.client.get(f"/compare/toggle/{obj.pk}/")
            response = self.client.get("/compare/")
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, obj.listing_code)