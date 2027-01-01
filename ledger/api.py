from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter
from rest_framework.views import APIView

from .models import Budget, Transaction
from .services import summarize


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ["id", "kind", "category", "amount", "occurred_on", "note"]


class BudgetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Budget
        fields = ["id", "category", "monthly_limit"]

    def validate_category(self, value):
        same = Budget.objects.filter(user=self.context["request"].user, category=value)
        if self.instance:
            same = same.exclude(pk=self.instance.pk)
        if same.exists():
            raise serializers.ValidationError("You already have a budget for this category.")
        return value


class OwnedViewSet(viewsets.ModelViewSet):
    """Users only ever see and change their own rows."""

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TransactionViewSet(OwnedViewSet):
    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer


class BudgetViewSet(OwnedViewSet):
    queryset = Budget.objects.all()
    serializer_class = BudgetSerializer


class DateRange(serializers.Serializer):
    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)

    def validate(self, data):
        today = timezone.localdate()
        end = data.get("end", today)
        start = data.get("start", end.replace(day=1))
        if start > end:
            raise serializers.ValidationError("start must not be after end.")
        return {"start": start, "end": end}


class SummaryView(APIView):
    def get(self, request):
        query = DateRange(data=request.query_params)
        query.is_valid(raise_exception=True)
        return Response(summarize(request.user, **query.validated_data))


router = DefaultRouter()
router.register("transactions", TransactionViewSet)
router.register("budgets", BudgetViewSet)
