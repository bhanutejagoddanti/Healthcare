from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import Doctor


class DoctorSerializer(serializers.ModelSerializer):
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)
    email = serializers.EmailField(
        validators=[
            UniqueValidator(
                queryset=Doctor.objects.all(),
                lookup="iexact",
                message="A doctor with this email already exists.",
            )
        ]
    )

    class Meta:
        model = Doctor
        fields = (
            "id", "name", "specialization", "email", "phone", "years_of_experience",
            "hospital", "created_by", "created_at", "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_at", "updated_at")

    def validate_email(self, value):
        return value.strip().lower()

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name cannot be blank.")
        return value

    def validate_specialization(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Specialization cannot be blank.")
        return value
