from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Budget, Transaction
from .tasks import send_budget_alerts, send_daily_summaries


class LedgerTests(APITestCase):
    def setUp(self):
        users = get_user_model().objects
        self.user = users.create_user("asha", "asha@example.com", "test-pass")
        self.other = users.create_user("ben", "ben@example.com", "test-pass")
        self.today = timezone.localdate()
        self.client.force_authenticate(self.user)

    def add(self, amount, category="food", kind="expense", user=None, day=None):
        return Transaction.objects.create(
            user=user or self.user,
            kind=kind,
            category=category,
            amount=Decimal(amount),
            occurred_on=day or self.today,
        )

    def test_login_is_required(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/transactions/").status_code, 403)

    def test_create_transaction(self):
        data = {"kind": "expense", "category": "food", "amount": "12.50", "occurred_on": self.today}
        self.assertEqual(self.client.post("/api/transactions/", data).status_code, 201)
        self.assertEqual(self.user.transactions.get().amount, Decimal("12.50"))
        data["amount"] = "-1"
        self.assertEqual(self.client.post("/api/transactions/", data).status_code, 400)

    def test_users_cannot_see_each_others_data(self):
        theirs = self.add("5", user=self.other)
        self.assertEqual(self.client.get("/api/transactions/").data["count"], 0)
        self.assertEqual(self.client.get(f"/api/transactions/{theirs.pk}/").status_code, 404)

    def test_duplicate_budget_is_rejected(self):
        data = {"category": "food", "monthly_limit": "100"}
        self.assertEqual(self.client.post("/api/budgets/", data).status_code, 201)
        self.assertEqual(self.client.post("/api/budgets/", data).status_code, 400)

    def test_summary(self):
        self.add("1000", "salary", "income")
        self.add("30.10")
        self.add("19.90")
        self.add("50", "travel")
        self.add("999", user=self.other)
        data = self.client.get("/api/summary/").data
        self.assertEqual(data["net"], Decimal("900.00"))
        self.assertEqual(data["expenses_by_category"]["food"], Decimal("50.00"))

    def test_summary_rejects_reversed_range(self):
        response = self.client.get("/api/summary/?start=2026-02-01&end=2026-01-01")
        self.assertEqual(response.status_code, 400)

    def test_daily_summary_goes_only_to_users_with_activity(self):
        self.add("20", day=self.today - timedelta(days=1))
        self.add("5", user=self.other)
        self.assertEqual(send_daily_summaries(), 1)
        self.assertEqual(mail.outbox[0].to, ["asha@example.com"])
        self.assertIn("Expenses: 20.00", mail.outbox[0].body)

    def test_budget_alert_is_sent_once(self):
        Budget.objects.create(user=self.user, category="food", monthly_limit=100)
        self.add("99.99")
        self.assertEqual(send_budget_alerts(), 0)
        self.add("0.01")
        self.assertEqual(send_budget_alerts(), 1)
        self.assertEqual(send_budget_alerts(), 0)
        self.assertEqual(len(mail.outbox), 1)
