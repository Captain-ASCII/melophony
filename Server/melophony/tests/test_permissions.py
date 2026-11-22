
import logging

from django.test import TestCase, RequestFactory
from django.contrib.auth.models import User, AnonymousUser
from unittest.mock import MagicMock

from melophony.permissions import IsOwnerOfInstance, UserPermissions
from melophony.models import Artist, File, Track

logging.basicConfig(level=logging.DEBUG)


class IsOwnerOfInstanceTestCase(TestCase):

    def setUp(self):
        self.permission = IsOwnerOfInstance()
        self.user1 = User.objects.create_user('user1', 'u1@test.com', 'pass123')
        self.user2 = User.objects.create_user('user2', 'u2@test.com', 'pass123')
        self.artist = Artist.objects.create(name='Test Artist', user=self.user1)

    def test_owner_has_permission(self):
        """Owner should have permission on their own objects."""
        request = MagicMock()
        request.user = self.user1
        self.assertTrue(
            self.permission.has_object_permission(request, None, self.artist)
        )

    def test_non_owner_denied(self):
        """Non-owner should be denied permission."""
        request = MagicMock()
        request.user = self.user2
        self.assertFalse(
            self.permission.has_object_permission(request, None, self.artist)
        )

    def test_file_permission_through_track(self):
        """File permission should check via associated track's user."""
        file_obj = File.objects.create(fileId='test-file-id', state=File.FILE_STATE.INITIAL)
        track = Track.objects.create(
            title='Test', file=file_obj, user=self.user1,
            duration=100, startTime=0, endTime=100,
            playCount=0, rating=0, progress=0
        )

        request = MagicMock()
        request.user = self.user1
        self.assertTrue(
            self.permission.has_object_permission(request, None, file_obj)
        )

        request.user = self.user2
        self.assertFalse(
            self.permission.has_object_permission(request, None, file_obj)
        )


class UserPermissionsTestCase(TestCase):

    def setUp(self):
        self.permission = UserPermissions()
        self.user = User.objects.create_user('testuser', 'test@test.com', 'pass123')
        self.superuser = User.objects.create_superuser('admin', 'admin@test.com', 'pass123')

    def test_create_allowed_for_all(self):
        """Anyone should be able to create (register)."""
        request = MagicMock()
        request.user = AnonymousUser()
        view = MagicMock()
        view.action = 'create'
        self.assertTrue(self.permission.has_permission(request, view))

    def test_login_allowed_for_all(self):
        """Anyone should be able to login."""
        request = MagicMock()
        request.user = AnonymousUser()
        view = MagicMock()
        view.action = 'login'
        self.assertTrue(self.permission.has_permission(request, view))

    def test_list_requires_superuser(self):
        """Listing users requires superuser."""
        view = MagicMock()
        view.action = 'list'

        request = MagicMock()
        request.user = self.user
        self.assertFalse(self.permission.has_permission(request, view))

        request.user = self.superuser
        self.assertTrue(self.permission.has_permission(request, view))

    def test_retrieve_requires_auth(self):
        """Retrieving a user requires authentication."""
        view = MagicMock()
        view.action = 'retrieve'

        request = MagicMock()
        request.user = self.user
        self.assertTrue(self.permission.has_permission(request, view))

    def test_object_permission_own_account(self):
        """User can only modify their own account."""
        request = MagicMock()
        request.user = self.user
        self.assertTrue(
            self.permission.has_object_permission(request, None, self.user)
        )
        # Cannot modify other user's account
        other_user = User.objects.create_user('other', 'other@test.com', 'pass123')
        self.assertFalse(
            self.permission.has_object_permission(request, None, other_user)
        )

    def test_superuser_can_modify_any(self):
        """Superuser can modify any account."""
        request = MagicMock()
        request.user = self.superuser
        self.assertTrue(
            self.permission.has_object_permission(request, None, self.user)
        )
