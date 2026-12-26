from django.contrib import admin

from .models import InternshipRequest, StudentProfile

admin.site.register(StudentProfile)
admin.site.register(InternshipRequest)
