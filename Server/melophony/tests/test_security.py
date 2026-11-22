
import json
import logging

from django.test import TestCase

from melophony.constants import Status, Message
from melophony.tests.utils import get_rest_methods, check_response, USER_NAME, USER_PASSWORD

logging.basicConfig(level=logging.DEBUG)


class AuthenticationSecurityTestCase(TestCase):
    """Tests for authentication and authorization security."""

    def setUp(self):
        self.post, self.get, self.patch, self.delete = get_rest_methods(self.client)

    def test_unauthenticated_access_denied(self):
        """Ensure unauthenticated requests are rejected."""
        response = self.get("/api/artist", auth=False)
        self.assertIn(response.status_code, [401, 403])

        response = self.get("/api/track", auth=False)
        self.assertIn(response.status_code, [401, 403])

        response = self.get("/api/playlist", auth=False)
        self.assertIn(response.status_code, [401, 403])

    def test_invalid_token_rejected(self):
        """Ensure invalid JWT tokens are rejected."""
        response = self.client.get(
            "/api/artist",
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer invalidtoken123"
        )
        self.assertIn(response.status_code, [401, 403])

    def test_expired_token_format(self):
        """Ensure malformed tokens are rejected."""
        response = self.client.get(
            "/api/artist",
            content_type="application/json",
            HTTP_AUTHORIZATION="not-a-bearer-token"
        )
        self.assertIn(response.status_code, [401, 403])

    def test_login_returns_token(self):
        """Ensure successful login returns a JWT token."""
        response = self.client.post(
            "/api/user/login",
            {"username": USER_NAME, "password": USER_PASSWORD},
            content_type="application/json"
        )
        self.assertEqual(response.status_code, Status.SUCCESS)
        self.assertIn('Token', response.headers)
        self.assertTrue(len(response.headers['Token']) > 0)

    def test_login_wrong_password(self):
        """Ensure wrong password is rejected."""
        response = self.client.post(
            "/api/user/login",
            {"username": USER_NAME, "password": "wrong_password"},
            content_type="application/json"
        )
        self.assertEqual(response.status_code, Status.UNAUTHORIZED)


class CrossUserIsolationTestCase(TestCase):
    """Tests to verify users cannot access each other's data."""

    def setUp(self):
        # Create first user and their data
        self.post1, self.get1, self.patch1, self.delete1 = get_rest_methods(self.client)
        self.post1("/api/artist", {'name': 'user1_artist'})

        # Create second user
        self.post1(
            "/api/user",
            {'username': 'user2', 'email': 'user2@test.com', 'password': 'Test1234!@#$',
             'first_name': 'User', 'last_name': 'Two'}
        )
        # Login as user2
        response = self.client.post(
            "/api/user/login",
            {"username": "user2", "password": "Test1234!@#$"},
            content_type="application/json"
        )
        token2 = response.headers.get('Token', '')

        def get2(path, auth=True, **kwargs):
            return self.client.get(path, content_type="application/json",
                                   HTTP_AUTHORIZATION=token2 if auth else "", **kwargs)
        def patch2(path, json_body, auth=True, **kwargs):
            return self.client.patch(path, json_body, content_type="application/json",
                                     HTTP_AUTHORIZATION=token2 if auth else "", **kwargs)
        def delete2(path, auth=True, **kwargs):
            return self.client.delete(path, content_type="application/json",
                                      HTTP_AUTHORIZATION=token2 if auth else "", **kwargs)

        self.get2 = get2
        self.patch2 = patch2
        self.delete2 = delete2

    def test_user_cannot_see_other_users_artists(self):
        """User2 should not see User1's artists in the list."""
        response = self.get2("/api/artist")
        data = json.loads(response.content)
        self.assertEqual(len(data), 0)

    def test_user_cannot_access_other_users_artist(self):
        """User2 should not be able to get User1's artist by ID."""
        response = self.get2("/api/artist/1")
        self.assertEqual(response.status_code, Status.NOT_FOUND)

    def test_user_cannot_update_other_users_artist(self):
        """User2 should not be able to update User1's artist."""
        response = self.patch2("/api/artist/1", {'name': 'hacked'})
        self.assertEqual(response.status_code, Status.NOT_FOUND)

    def test_user_cannot_delete_other_users_artist(self):
        """User2 should not be able to delete User1's artist."""
        response = self.delete2("/api/artist/1")
        self.assertEqual(response.status_code, Status.NOT_FOUND)


class InputValidationTestCase(TestCase):
    """Tests for input validation on user registration."""

    def setUp(self):
        self.post, self.get, self.patch, self.delete = get_rest_methods(self.client)

    def test_registration_missing_fields(self):
        """Ensure registration fails with missing fields."""
        incomplete = {'username': 'test'}
        response = self.post("/api/user", incomplete)
        self.assertEqual(response.status_code, Status.BAD_REQUEST)

    def test_registration_invalid_email(self):
        """Ensure registration fails with invalid email."""
        user = {
            'username': 'testuser',
            'email': 'not-an-email',
            'password': 'StrongPass123!',
            'first_name': 'Test',
            'last_name': 'User'
        }
        response = self.post("/api/user", user)
        self.assertEqual(response.status_code, Status.BAD_REQUEST)
        data = json.loads(response.content)
        # Should be empty (error response)
        self.assertEqual(data, {})

    def test_registration_short_username(self):
        """Ensure registration fails with too-short username."""
        user = {
            'username': 'ab',
            'email': 'test@example.com',
            'password': 'StrongPass123!',
            'first_name': 'Test',
            'last_name': 'User'
        }
        response = self.post("/api/user", user)
        self.assertEqual(response.status_code, Status.BAD_REQUEST)

    def test_registration_weak_password(self):
        """Ensure registration fails with too-weak password."""
        user = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': '123',
            'first_name': 'Test',
            'last_name': 'User'
        }
        response = self.post("/api/user", user)
        self.assertEqual(response.status_code, Status.BAD_REQUEST)
