# DTI412_Lab07

Smart Internship Management System API using DRF ModelViewSet and DefaultRouter.

## Run

```
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/api/v1/

Student profiles need an existing user. Create one with `python manage.py createsuperuser` and send its id as `user`.

## Advanced challenges

- Writable nested serializer: send `student_detail` when creating or updating a request.
- Filter and search: `?status=APPROVED` and `?search=TechCorp`.
- Permissions: log in at `/api-auth/login/`. Students write only their own requests, other users read only, and staff approve or reject.

Run the tests with `python manage.py test`.
