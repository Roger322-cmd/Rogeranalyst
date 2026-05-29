import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myportfolio.settings')
django.setup()
from django.test import Client
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile

user = User.objects.filter(username='testuser').first()
if not user:
    user = User(username='testuser', email='test@example.com')
    user.set_password('testpassword')
    user.save()
print('user_exists', user.username)
client = Client(HTTP_HOST='localhost')
print('logged_in', client.login(username='testuser', password='testpassword'))
csv_content = b"col1,col2\n1,2\n3,4\n"
file = SimpleUploadedFile('test.csv', csv_content, content_type='text/csv')
response = client.post('/excel/upload/', {'file': file}, follow=True)
print('status_code', response.status_code)
print('redirect_chain', response.redirect_chain)
print('content', response.content[:800])
