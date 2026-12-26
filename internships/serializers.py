from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import InternshipRequest, StudentProfile


class StudentProfileSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        write_only=True,
        validators=[UniqueValidator(queryset=StudentProfile.objects.all())],
    )
    full_name = serializers.CharField(source='user.get_full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = StudentProfile
        fields = ['id', 'user', 'student_id', 'full_name', 'email', 'gpa', 'major']

    def validate_gpa(self, value):
        if value < 2.00:
            raise serializers.ValidationError(
                "GPA must be at least 2.00 to apply for an internship."
            )
        return value


class NestedStudentSerializer(StudentProfileSerializer):
    """Student data written inside an internship request."""

    user = None

    class Meta(StudentProfileSerializer.Meta):
        fields = ['id', 'student_id', 'full_name', 'email', 'gpa', 'major']
        # Uniqueness is checked by the parent, which knows the profile being edited.
        extra_kwargs = {'student_id': {'validators': []}}


class InternshipRequestSerializer(serializers.ModelSerializer):
    student = serializers.PrimaryKeyRelatedField(
        queryset=StudentProfile.objects.all(), required=False
    )
    student_detail = NestedStudentSerializer(source='student', required=False)

    class Meta:
        model = InternshipRequest
        fields = [
            'id', 'student', 'student_detail', 'company_name',
            'position', 'start_date', 'end_date', 'status', 'created_at',
        ]
        read_only_fields = ['status', 'created_at']

    def validate(self, data):
        # A PATCH may send only one date, so fall back to the saved value.
        start_date = data.get('start_date', getattr(self.instance, 'start_date', None))
        end_date = data.get('end_date', getattr(self.instance, 'end_date', None))

        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError({
                "end_date": "End date must be strictly after the start date."
            })

        # In nested input the profile arrives under the key "student".
        if isinstance(data.get('student'), dict):
            self._validate_nested(data['student'])
        elif not self.instance and 'student' not in data:
            raise serializers.ValidationError({
                "student": "Send either student or student_detail."
            })
        return data

    def _validate_nested(self, profile_data):
        if 'student' in self.initial_data:
            raise serializers.ValidationError({
                "student": "Send either student or student_detail, not both."
            })

        profile = self._current_profile()
        if profile is None:
            user = self.context['request'].user
            if not user.is_authenticated:
                raise serializers.ValidationError({
                    "student_detail": "Log in to create a student profile."
                })
            missing = {'student_id', 'gpa', 'major'} - set(profile_data)
            if missing:
                raise serializers.ValidationError({
                    "student_detail": f"Missing fields: {', '.join(sorted(missing))}"
                })

        student_id = profile_data.get('student_id')
        others = StudentProfile.objects.filter(student_id=student_id)
        if profile:
            others = others.exclude(pk=profile.pk)
        if student_id and others.exists():
            raise serializers.ValidationError({
                "student_detail": "This student_id is already in use."
            })

    def _current_profile(self):
        if self.instance:
            return self.instance.student
        user = self.context['request'].user
        return StudentProfile.objects.filter(user_id=user.id).first()

    def _save_profile(self, profile_data):
        profile = self._current_profile()
        if profile is None:
            return StudentProfile.objects.create(
                user=self.context['request'].user, **profile_data
            )
        for field, value in profile_data.items():
            setattr(profile, field, value)
        profile.save()
        return profile

    @transaction.atomic
    def create(self, validated_data):
        if isinstance(validated_data.get('student'), dict):
            validated_data['student'] = self._save_profile(validated_data['student'])
        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        if isinstance(validated_data.get('student'), dict):
            validated_data['student'] = self._save_profile(validated_data['student'])
        return super().update(instance, validated_data)
