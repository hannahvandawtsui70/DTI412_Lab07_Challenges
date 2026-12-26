from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import InternshipRequest, StudentProfile
from .serializers import InternshipRequestSerializer, StudentProfileSerializer


class StudentProfileViewSet(viewsets.ModelViewSet):
    queryset = StudentProfile.objects.select_related('user').order_by('id')
    serializer_class = StudentProfileSerializer


class InternshipRequestViewSet(viewsets.ModelViewSet):
    queryset = InternshipRequest.objects.select_related('student__user').order_by('id')
    serializer_class = InternshipRequestSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['status']
    search_fields = ['company_name']

    @action(detail=True, methods=['post'], url_path='approve')
    def approve_request(self, request, pk=None):
        return self._set_status('APPROVED', "Internship request successfully approved.")

    @action(detail=True, methods=['post'], url_path='reject')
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
