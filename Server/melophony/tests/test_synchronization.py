
import json
import logging

from django.test import TestCase
from mock import patch

from melophony.constants import Status, Message
from melophony.track_providers import register_provider

from melophony.tests.utils import get_rest_methods, get_request, check_response, PROVIDER_KEY, TestProvider

logging.basicConfig(level=logging.DEBUG)


class SynchronizationTestCase(TestCase):

    @patch('uuid.uuid4')
    def setUp(self, patched_uuid):
        self.post, self.get, self.patch, self.delete = get_rest_methods(self.client)
        self.request = get_request()
        self.maxDiff = None

        register_provider(PROVIDER_KEY, TestProvider())
        self.post("/api/artist", {'name': 'sync_artist'})
        patched_uuid.return_value = 'syncFileId'
        self.post("/api/track", {'providerKey': PROVIDER_KEY, 'artists': [1]})

    def test_sync_empty_list(self):
        """Empty modifications list should succeed with 0 updates."""
        response = self.post("/api/synchronization", [])
        data = json.loads(response.content)
        self.assertEqual(data['nbUpdates'], 0)

    def test_sync_invalid_format_not_list(self):
        """Non-list body should be rejected."""
        response = self.post("/api/synchronization", {"not": "a list"})
        self.assertEqual(response.status_code, Status.BAD_REQUEST)

    def test_sync_missing_mandatory_keys(self):
        """Modifications missing required keys should be rejected."""
        modifications = [{'modificationType': 'CREATION'}]  # Missing other keys
        response = self.post("/api/synchronization", modifications)
        self.assertEqual(response.status_code, Status.BAD_REQUEST)

    def test_sync_invalid_object_type(self):
        """Unknown object type should be rejected."""
        modifications = [{
            'modificationType': 'CREATION',
            'objectType': 'UnknownType',
            'modificationDateTime': '2024-01-01T00:00:00.000000Z',
            'modificationData': {}
        }]
        response = self.post("/api/synchronization", modifications)
        self.assertEqual(response.status_code, Status.BAD_REQUEST)

    def test_sync_invalid_modification_type(self):
        """Unknown modification type should be rejected."""
        modifications = [{
            'modificationType': 'UNKNOWN',
            'objectType': 'Artist',
            'modificationDateTime': '2024-01-01T00:00:00.000000Z',
            'modificationData': {}
        }]
        response = self.post("/api/synchronization", modifications)
        self.assertEqual(response.status_code, Status.BAD_REQUEST)

    def test_sync_invalid_datetime(self):
        """Unparseable datetime should be rejected."""
        modifications = [{
            'modificationType': 'CREATION',
            'objectType': 'Artist',
            'modificationDateTime': 'not-a-date',
            'modificationData': {}
        }]
        response = self.post("/api/synchronization", modifications)
        self.assertEqual(response.status_code, Status.BAD_REQUEST)

    def test_sync_create_artist(self):
        """Should be able to create an artist via sync."""
        modifications = [{
            'modificationType': 'CREATION',
            'objectType': 'Artist',
            'modificationDateTime': '2024-06-01T12:00:00.000000Z',
            'modificationData': {
                'id': 100,
                'name': 'synced_artist',
                'imageUrl': None,
                'imageName': None,
            }
        }]
        response = self.post("/api/synchronization", modifications)
        data = json.loads(response.content)
        self.assertEqual(data['nbUpdates'], 1)

    def test_sync_create_track(self):
        """Track creation through synchronization should be handled like other objects."""
        modifications = [{
            'modificationType': 'CREATION',
            'objectType': 'Track',
            'modificationDateTime': '2024-06-01T12:00:00.000000Z',
            'modificationData': {
                'id': 100,
                'title': 'synced_track',
                'file': 1,
                'artists': [],
                'duration': 100,
                'startTime': 0,
                'endTime': 100,
                'playCount': 0,
                'rating': 0,
                'progress': 0,
            }
        }]
        response = self.post("/api/synchronization", modifications)
        data = json.loads(response.content)
        self.assertEqual(data['nbUpdates'], 1)

    def test_sync_delete_artist(self):
        """Should be able to delete an artist via sync."""
        modifications = [{
            'modificationType': 'DELETION',
            'objectType': 'Artist',
            'modificationDateTime': '2024-06-01T12:00:00.000000Z',
            'modificationData': {'id': 1}
        }]
        response = self.post("/api/synchronization", modifications)
        data = json.loads(response.content)
        self.assertEqual(data['nbUpdates'], 1)

    def test_sync_delete_nonexistent(self):
        """Deleting a non-existent object should not count as update."""
        modifications = [{
            'modificationType': 'DELETION',
            'objectType': 'Artist',
            'modificationDateTime': '2024-06-01T12:00:00.000000Z',
            'modificationData': {'id': 999}
        }]
        response = self.post("/api/synchronization", modifications)
        data = json.loads(response.content)
        self.assertEqual(data['nbUpdates'], 0)
