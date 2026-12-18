from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from core.permissions import IsCreatorOrReadOnly

from .models import Doctor
from .serializers import DoctorSerializer


class DoctorViewSet(viewsets.ModelViewSet):
    """
    Doctors form a shared directory: every authenticated user can list and view
    all doctors, but only the user who added a doctor may update or delete it.
    Supports ?specialization=<text> and ?search=<name> filters.
    """

    serializer_class = DoctorSerializer
    permission_classes = (IsAuthenticated, IsCreatorOrReadOnly)

    def get_queryset(self):
        qs = Doctor.objects.all()
        specialization = self.request.query_params.get("specialization")
        search = self.request.query_params.get("search")
        if specialization:
            qs = qs.filter(specialization__icontains=specialization)
        if search:
            qs = qs.filter(name__icontains=search)
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
