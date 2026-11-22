
import logging
import os
import tempfile

from unittest import TestCase
from unittest.mock import patch, MagicMock

import melophony.providers.upload_file_provider  # noqa: F401  ensure submodule attribute on package
from melophony.providers.upload_file_provider import TrackProvider as UploadProvider
from melophony.track_providers import register_provider, unregister_provider, get_provider

logging.basicConfig(level=logging.DEBUG)


class UploadProviderTestCase(TestCase):
    """Tests for the upload file provider."""

    def setUp(self):
        self.provider = UploadProvider()

    def test_provider_key(self):
        self.assertEqual(self.provider.get_provider_key(), 'upload_file_provider')

    def test_add_file_no_data(self):
        """Should fail when no data is provided."""
        success, message = self.provider.add_file('/tmp/test.m4a', {}, None)
        self.assertFalse(success)
        self.assertEqual(message, "No file provided")

    def test_get_extra_track_info_with_title(self):
        """Should return provided title."""
        title, duration = self.provider.get_extra_track_info(
            {'title': 'My Track', 'duration': 200}, None
        )
        self.assertEqual(title, 'My Track')
        self.assertEqual(duration, 200)

    def test_get_extra_track_info_default_title(self):
        """Should generate default title when none provided."""
        title, duration = self.provider.get_extra_track_info({}, None)
        self.assertTrue(title.startswith('uploaded_track_'))

    def test_check_type_audio(self):
        """Should accept audio files."""
        with patch('melophony.providers.upload_file_provider.filetype') as mock_ft:
            mock_kind = MagicMock()
            mock_kind.mime = 'audio/mpeg'
            mock_kind.extension = 'mp3'
            mock_ft.guess.return_value = mock_kind
            self.assertTrue(self.provider._check_type('/tmp/test.mp3'))

    def test_check_type_rejects_non_audio(self):
        """Should reject non-audio files."""
        with patch('melophony.providers.upload_file_provider.filetype') as mock_ft:
            mock_kind = MagicMock()
            mock_kind.mime = 'video/mp4'
            mock_kind.extension = 'mp4'
            mock_ft.guess.return_value = mock_kind
            self.assertFalse(self.provider._check_type('/tmp/test.mp4'))

    def test_check_type_rejects_unknown(self):
        """Should reject files with unknown type."""
        with patch('melophony.providers.upload_file_provider.filetype') as mock_ft:
            mock_ft.guess.return_value = None
            self.assertFalse(self.provider._check_type('/tmp/test.bin'))


class ProviderRegistryTestCase(TestCase):
    """Tests for the provider registry."""

    def test_register_and_get(self):
        """Should be able to register and retrieve a provider."""
        from melophony.tests.utils import TestProvider
        provider = TestProvider()
        register_provider('test_registry', provider)
        self.assertEqual(get_provider('test_registry'), provider)
        unregister_provider('test_registry')

    def test_get_nonexistent(self):
        """Should return None for unknown provider key."""
        self.assertIsNone(get_provider('nonexistent_provider'))

    def test_unregister(self):
        """Should be able to unregister a provider."""
        from melophony.tests.utils import TestProvider
        register_provider('test_unregister', TestProvider())
        unregister_provider('test_unregister')
        self.assertIsNone(get_provider('test_unregister'))
