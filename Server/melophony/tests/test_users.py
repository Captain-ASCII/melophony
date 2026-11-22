
import logging

from django.test import TestCase

from melophony.constants import Status, Message
from melophony.models import User

from melophony.tests.utils import get_request, get_rest_methods, check_response, USER_NAME, USER_FIRST_NAME, USER_LAST_NAME, USER_EMAIL, USER_PASSWORD

logging.basicConfig(level=logging.DEBUG)


class UserTestCase(TestCase):

    def setUp(self):
        logging.debug('Run test: ' + str(self._testMethodName))
        self.post, self.get, self.patch, self.delete = get_rest_methods(self.client)
        self.request = get_request()

    def test_create_user(self):
        # Missing parameters
        check_response(self, self.post("/api/user", {}), None, Status.BAD_REQUEST, 'Missing required field: username')

        # Weak password
        user_weak = {'username': 'testuser', 'email': 'hello@example.com', 'password': '123', 'first_name': 'first', 'last_name': 'last'}
        response = self.post("/api/user", user_weak)
        self.assertEqual(response.status_code, Status.BAD_REQUEST)

        # Success
        user = {'username': 'testuser', 'email': 'hello@example.com', 'password': 'StrongPass123!@#$', 'first_name': 'first', 'last_name': 'last'}
        expected_user = {'id': 2, 'username': 'testuser', 'first_name': 'first', 'last_name': 'last'}
        check_response(self, self.post("/api/user", user), expected_user, Status.CREATED, Message.CREATED)

        # Try to add user with same user name
        check_response(self, self.post("/api/user", user), None, Status.BAD_REQUEST, 'Username already in use')

    def test_login(self):
        # Missing parameters
        check_response(self, self.post("/api/user/login", {}, auth=False), None, Status.BAD_REQUEST, 'Missing mandatory parameters: [username, password]')

        # Invalid credentials
        user_request = {'username': 'not_existing', 'password': 'password'}
        check_response(self, self.post("/api/user/login", user_request, auth=False), None, Status.UNAUTHORIZED, 'Invalid credentials')

        user_request = {'username': USER_NAME, 'password': 'password2'}
        check_response(self, self.post("/api/user/login", user_request, auth=False), None, Status.UNAUTHORIZED, 'Invalid credentials')

        # Login OK
        user_request = {'username': USER_NAME, 'password': USER_PASSWORD}
        check_response(self, self.post("/api/user/login", user_request, auth=False), self._get_user_data(), Status.SUCCESS, 'Successfully authenticated')

    def test_get_user(self):
        check_response(self, self.get("/api/user/1"), self._get_user_data())

    def test_update_user(self):
        check_response(self, self.get("/api/user/1"), self._get_user_data())
        self._check_db_user(USER_NAME, USER_PASSWORD, USER_EMAIL, USER_FIRST_NAME, USER_LAST_NAME)

        user_modifications = {
            'username': 'cannot_change',
            'password': 'new_pass',
            'email': 'cannot_change',
            'first_name': 'new_first',
            'last_name': 'new_last'
        }
        new_user_data = self._get_user_data(USER_NAME, 'new_first', 'new_last')
        check_response(self, self.patch("/api/user/1", user_modifications), new_user_data, message='User updated successfully')

        check_response(self, self.get("/api/user/1"), new_user_data)
        self._check_db_user(USER_NAME, 'new_pass', USER_EMAIL, 'new_first', 'new_last')

    def test_delete_user(self):
        # Delete current user
        self.assertEqual(User.objects.all().count(), 1)
        check_response(self, self.delete("/api/user/1"), self._get_user_data(user_id=1), message='User deleted')
        self.assertEqual(User.objects.all().count(), 0)

    def _check_db_user(self, username, password, email, first_name, last_name):
        user = User.objects.get(username=username)
        self.assertEqual(user.username, username)
        self.assertTrue(user.check_password(password))
        self.assertEqual(user.email, email)
        self.assertEqual(user.first_name, first_name)
        self.assertEqual(user.last_name, last_name)

    def _get_user_data(self, username=USER_NAME, first_name=USER_FIRST_NAME, last_name=USER_LAST_NAME, user_id=1):
        return {'id': user_id, 'username': username, 'first_name': first_name, 'last_name': last_name}
