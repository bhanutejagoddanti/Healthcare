from django.db.models import F
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from doctors.models import Doctor
from patients.models import Patient

from .models import PatientDoctorMapping
from .serializers import AssignedDoctorSerializer, PatientDoctorMappingSerializer


class MappingListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/mappings/ — all mappings for patients owned by the current user.
    POST /api/mappings/ — assign a doctor to one of the current user's patients.
    """

    serializer_class = PatientDoctorMappingSerializer

    def get_queryset(self):
        return PatientDoctorMapping.objects.filter(
            patient__created_by=self.request.user
        ).select_related("patient", "doctor")

    def perform_create(self, serializer):
        serializer.save(assigned_by=self.request.user)


class MappingDetailView(APIView):
    """
    The spec uses the same URL shape for two different lookups:

    GET    /api/mappings/<patient_id>/ — all doctors assigned to that patient.
    DELETE /api/mappings/<id>/         — remove that mapping (by mapping id).
    """

    def get(self, request, pk):
        patient = get_object_or_404(Patient, pk=pk, created_by=request.user)
        doctors = (
            Doctor.objects.filter(patient_mappings__patient=patient)
            .annotate(
                mapping_id=F("patient_mappings__id"),
                assigned_at=F("patient_mappings__created_at"),
            )
            .order_by("-assigned_at")
        )
        return Response(
            {
                "patient_id": patient.id,
                "patient_name": patient.name,
                "count": len(doctors),
                "doctors": AssignedDoctorSerializer(doctors, many=True).data,
            }
        )

    def delete(self, request, pk):
        mapping = get_object_or_404(
            PatientDoctorMapping, pk=pk, patient__created_by=request.user
        )
        mapping.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
