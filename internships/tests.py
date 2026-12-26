from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from .models import InternshipRequest, StudentProfile

URL = '/api/v1/requests/'
DATA = {
    'company_name': 'TechCorp', 'position': 'Intern',
    'start_date': '2027-06-01', 'end_date': '2027-09-30',
}
PROFILE = {'student_id': 'STU001', 'gpa': '3.45', 'major': 'IT'}


class ChallengeTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user('owner', password='x')
        self.other = User.objects.create_user('other', password='x')

    def create(self):
        self.client.force_authenticate(self.owner)
        return self.client.post(URL, {**DATA, 'student_detail': PROFILE}, format='json')

    def test_nested_create_and_update(self):
        response = self.create()
        self.assertEqual(response.status_code, 201)
        response = self.client.patch(
            f"{URL}{response.data['id']}/",
            {'student_detail': {'major': 'DTI'}}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(StudentProfile.objects.get().major, 'DTI')

    def test_nested_validation(self):
        self.client.force_authenticate(self.owner)
        data = {**DATA, 'student_detail': {**PROFILE, 'gpa': '1.50'}}
        self.assertEqual(self.client.post(URL, data, format='json').status_code, 400)
        self.assertEqual(StudentProfile.objects.count(), 0)

    def test_filter_and_search(self):
        self.create()
        self.assertEqual(len(self.client.get(URL + '?status=APPROVED').data), 0)
        self.assertEqual(len(self.client.get(URL + '?search=TechCorp').data), 1)

    def test_permissions(self):
        pk = self.create().data['id']
        self.assertEqual(self.client.post(f'{URL}{pk}/approve/').status_code, 403)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(URL).status_code, 200)
        self.assertEqual(self.client.delete(f'{URL}{pk}/').status_code, 403)
        StudentProfile.objects.create(user=self.other, student_id='STU002',
                                      gpa='3.00', major='IT')
        self.assertEqual(self.client.patch(f'{URL}{pk}/', {}).status_code, 403)
        data = {**DATA, 'student': InternshipRequest.objects.get().student_id}
        self.assertEqual(self.client.post(URL, data).status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(URL).status_code, 403)
