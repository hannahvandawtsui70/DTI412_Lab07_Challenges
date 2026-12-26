from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from .models import InternshipRequest, StudentProfile
from .permissions import IsProfileOwnerOrReadOnly, IsStudentOrReadOnly
from .serializers import InternshipRequestSerializer, StudentProfileSerializer


class StudentProfileViewSet(viewsets.ModelViewSet):
    queryset = StudentProfile.objects.select_related('user').order_by('id')
    serializer_class = StudentProfileSerializer
    permission_classes = [IsProfileOwnerOrReadOnly]

    def perform_create(self, serializer):
        self._check_owner(serializer)
        serializer.save()

    def perform_update(self, serializer):
        self._check_owner(serializer)
        serializer.save()

    def _check_owner(self, serializer):
        user = serializer.validated_data.get('user')
        if user and user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You can only manage your own profile.")


class InternshipRequestViewSet(viewsets.ModelViewSet):
    queryset = InternshipRequest.objects.select_related('student__user').order_by('id')
    serializer_class = InternshipRequestSerializer
    permission_classes = [IsStudentOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['status']
    search_fields = ['company_name']

    def perform_create(self, serializer):
        self._check_owner(serializer)
        serializer.save()

    def perform_update(self, serializer):
        self._check_owner(serializer)
        serializer.save()

    def _check_owner(self, serializer):
        # "student" is a profile when sent by id, and a dict when nested.
        student = serializer.validated_data.get('student')
        if isinstance(student, StudentProfile) and student.user != self.request.user:
            raise PermissionDenied("You can only use your own student profile.")

    @action(detail=True, methods=['post'], url_path='approve',
            permission_classes=[IsAdminUser])
    def approve_request(self, request, pk=None):
        return self._set_status('APPROVED', "Internship request successfully approved.")

    @action(detail=True, methods=['post'], url_path='reject',
            permission_classes=[IsAdminUser])
    def reject_request(self, request, pk=None):
        return self._set_status('REJECTED', "Internship request successfully rejected.")

    def _set_status(self, new_status, message):
        internship_req = self.get_object()
        internship_req.status = new_status
        internship_req.save(update_fields=['status'])
        serializer = self.get_serializer(internship_req)
        return Response(
            {"message": message, "data": serializer.data},
            status=status.HTTP_200_OK,
        )
