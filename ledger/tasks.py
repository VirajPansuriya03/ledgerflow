from datetime import timedelta

from celery import shared_task
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.utils import timezone

from .models import Budget
from .services import spent_this_month, summarize


@shared_task
def send_daily_summaries() -> int:
    """Email yesterday's totals to every user who had transactions."""
    day = timezone.localdate() - timedelta(days=1)
    users = (
        get_user_model()
        .objects.filter(is_active=True, transactions__occurred_on=day)
        .exclude(email="")
        .distinct()
    )
    for user in users:
        s = summarize(user, day, day)
        lines = [f"Income: {s['income']}", f"Expenses: {s['expenses']}", f"Net: {s['net']}", ""]
        lines += [f"{name}: {total}" for name, total in s["expenses_by_category"].items()]
        send_mail(f"Your summary for {day}", "\n".join(lines), None, [user.email])
    return len(users)


@shared_task
def send_budget_alerts() -> int:
    """Email once per month when a budget is used up."""
    today = timezone.localdate()
    month = today.replace(day=1)
    sent = 0
    budgets = Budget.objects.filter(user__is_active=True).exclude(user__email="")
    for budget in budgets.exclude(alerted_month=month).select_related("user"):
        spent = spent_this_month(budget, today)
        if spent < budget.monthly_limit:
            continue
        # Claim the alert first, so two workers can't both send it.
        claimed = (
            Budget.objects.filter(pk=budget.pk)
            .exclude(alerted_month=month)
            .update(alerted_month=month)
        )
        if claimed:
            send_mail(
                f"Budget reached: {budget.category}",
                f"You have spent {spent} of {budget.monthly_limit} this month.",
                None,
                [budget.user.email],
            )
            sent += 1
    return sent
