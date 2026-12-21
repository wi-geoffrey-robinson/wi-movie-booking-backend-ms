from rest_framework.generics import ListCreateAPIView, RetrieveUpdateAPIView

from api.models import Studio, User
from api.pagination import StandardPagination
from api.permissions import IsAdminRole, IsStudioUser
from api.serializers import StudioSerializer


class StudioQuerysetMixin:
    """Admins see every studio. A studio account sees only its own."""

    def get_queryset(self):
        user = self.request.user
        queryset = Studio.objects.order_by("id")
        if user.role == User.Role.ADMIN:
            return queryset
        return queryset.filter(pk=user.studio_id)


class StudioListCreateView(StudioQuerysetMixin, ListCreateAPIView):
    """
    GET: paginated list of studios (a studio account gets just its own).
    POST: an admin creates a studio. It starts PENDING unless `status` is sent.
    """

    serializer_class = StudioSerializer
    pagination_class = StandardPagination

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminRole()]
        return [(IsAdminRole | IsStudioUser)()]


class StudioDetailView(StudioQuerysetMixin, RetrieveUpdateAPIView):
    """
    GET: one studio. PUT: replace its details (an admin can also change `status`).
    PATCH and DELETE are not offered.
    """

    serializer_class = StudioSerializer
    permission_classes = [IsAdminRole | IsStudioUser]
    http_method_names = ["get", "put", "head", "options"]

    def perform_update(self, serializer):
        studio = serializer.save()
        # TODO (Kafka adapter): publish the studio-verified event from here.
        #  Read `serializer.instance.status` BEFORE calling serializer.save()
        #  above, and only when it was not VERIFIED and `studio.status` now is,
        #  push StudioVerified(studio_id=str(studio.pk)) with KafkaProducerAdapter
        #  inside transaction.on_commit(...), so a rolled-back save sends nothing.
        return studio
