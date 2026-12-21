from rest_framework import serializers

from api.models import Studio, User


class StudioSerializer(serializers.ModelSerializer):
    """
    A studio as seen through /studios/. Only an admin account can set `status`
    (that is how a studio is verified or suspended). For everyone else it is
    read-only, so a studio cannot verify itself.
    """

    class Meta:
        model = Studio
        fields = [
            "id",
            "name",
            "legal_name",
            "contact_email",
            "registration_number",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not (
            user and user.is_authenticated and user.role == User.Role.ADMIN
        ):
            self.fields["status"].read_only = True
