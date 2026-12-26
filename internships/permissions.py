from rest_framework import permissions


class IsStudentOrReadOnly(permissions.BasePermission):
    """Students write their own requests; other logged-in users only read."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        # A new student has no profile yet and creates one with student_detail.
        # Using another student's id is rejected by the view.
        if request.method == 'POST':
            return True
        return hasattr(request.user, 'student_profile')

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.student.user_id == request.user.id


class IsProfileOwnerOrReadOnly(permissions.BasePermission):
    """Logged-in users read profiles; only the owner or staff can change one."""

    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_staff or obj.user_id == request.user.id
