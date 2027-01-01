from datetime import date
from decimal import Decimal

from django.db.models import Sum

from .models import Budget, Transaction

ZERO = Decimal("0.00")


def summarize(user, start: date, end: date) -> dict:
    """Totals for an inclusive date range."""
    rows = (
        Transaction.objects.filter(user=user, occurred_on__range=(start, end))
        .order_by()
        .values("kind", "category")
        .annotate(total=Sum("amount"))
    )
    income = sum((r["total"] for r in rows if r["kind"] == Transaction.Kind.INCOME), ZERO)
    expenses = {r["category"]: r["total"] for r in rows if r["kind"] == Transaction.Kind.EXPENSE}
    spent = sum(expenses.values(), ZERO)
    return {
        "start": start,
        "end": end,
        "income": income,
        "expenses": spent,
        "net": income - spent,
        "expenses_by_category": dict(sorted(expenses.items())),
    }


def spent_this_month(budget: Budget, today: date) -> Decimal:
    total = Transaction.objects.filter(
        user=budget.user,
        kind=Transaction.Kind.EXPENSE,
        category=budget.category,
        occurred_on__range=(today.replace(day=1), today),
    ).aggregate(total=Sum("amount"))["total"]
    return total or ZERO
