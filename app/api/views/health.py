from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status


class HealthView(APIView):
    """
    Health check endpoint returning the service name and status.

    This endpoint provides a basic health check to indicate if the Django
    application is up and running. Customize the response as needed to
    include additional health check details.
    """

    service_name: str = "experimental"

    def get(self, request):
        message = f"{self.service_name} MS is up and running."
        return Response({"message": message}, status=status.HTTP_200_OK)
