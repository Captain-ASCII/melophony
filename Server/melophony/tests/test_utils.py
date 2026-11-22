
import logging
import os
import tempfile
import shutil

from unittest import TestCase
from unittest.mock import patch, MagicMock

from melophony.views.utils import (
    get_file_path, download_image, convert_to_webp,
    _validate_path_within_files_dir, _is_private_ip,
    FILES_DIR, response,
)
from melophony.constants import Status, Message

logging.basicConfig(level=logging.DEBUG)


class PathTraversalTestCase(TestCase):
    """Tests for path traversal prevention."""

    def test_normal_path(self):
        """Normal paths should work fine."""
        path = get_file_path('tracks', 'abc123', 'm4a')
        self.assertTrue(path.endswith('abc123.m4a'))
        self.assertIn('tracks', path)

    def test_path_traversal_dotdot(self):
        """Paths with .. should be rejected."""
        with self.assertRaises(ValueError):
            get_file_path('tracks', '../../etc/passwd')

    def test_path_traversal_dotdot_in_directory(self):
        """Directory traversal should be rejected."""
        with self.assertRaises(ValueError):
            get_file_path('../../../etc', 'passwd')

    def test_path_traversal_absolute(self):
        """Absolute paths disguised as names should be rejected."""
        with self.assertRaises(ValueError):
            get_file_path('tracks', '/etc/passwd')

    def test_validate_path_within_files_dir(self):
        """Direct validation function should work."""
        valid_path = os.path.join(FILES_DIR, 'tracks', 'test.m4a')
        result = _validate_path_within_files_dir(valid_path)
        self.assertTrue(result.startswith(os.path.realpath(FILES_DIR)))


class SSRFProtectionTestCase(TestCase):
    """Tests for SSRF protection in image download."""

    def test_private_ip_detected(self):
        """Private IPs should be detected."""
        self.assertTrue(_is_private_ip('127.0.0.1'))
        self.assertTrue(_is_private_ip('localhost'))
        self.assertTrue(_is_private_ip('10.0.0.1'))
        self.assertTrue(_is_private_ip('192.168.1.1'))
        self.assertTrue(_is_private_ip('172.16.0.1'))

    def test_download_image_rejects_private_ip(self):
        """Image download should reject private IPs."""
        result = download_image('test_dir', 'http://127.0.0.1/image.png')
        self.assertIsNone(result)

        result = download_image('test_dir', 'http://localhost/image.png')
        self.assertIsNone(result)

        result = download_image('test_dir', 'http://192.168.1.1/image.png')
        self.assertIsNone(result)

    def test_download_image_rejects_non_http(self):
        """Image download should reject non-HTTP URLs."""
        result = download_image('test_dir', 'ftp://example.com/image.png')
        self.assertIsNone(result)

        result = download_image('test_dir', None)
        self.assertIsNone(result)

        result = download_image('test_dir', 'file:///etc/passwd')
        self.assertIsNone(result)

    @patch('melophony.views.utils.requests.get')
    @patch('melophony.views.utils._is_private_ip', return_value=False)
    def test_download_image_rejects_non_image_content_type(self, _, mock_get):
        """Image download should reject non-image content types."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {'Content-Type': 'text/html'}
        mock_get.return_value = mock_response

        result = download_image('test_dir', 'https://example.com/not-an-image')
        self.assertIsNone(result)

    @patch('melophony.views.utils.requests.get')
    @patch('melophony.views.utils._is_private_ip', return_value=False)
    def test_download_image_rejects_large_files(self, _, mock_get):
        """Image download should reject files exceeding size limit."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {'Content-Type': 'image/jpeg'}
        # Generate chunks exceeding 10MB
        large_chunk = b'x' * (11 * 1024 * 1024)
        mock_response.iter_content = MagicMock(return_value=[large_chunk])
        mock_get.return_value = mock_response

        result = download_image('test_dir', 'https://example.com/huge.jpg')
        self.assertIsNone(result)


class ResponseTestCase(TestCase):
    """Tests for the response utility function."""

    def test_success_response(self):
        """Normal success response."""
        r = response({'key': 'value'})
        self.assertEqual(r.status_code, Status.SUCCESS)
        self.assertEqual(r.headers['Message'], Message.SUCCESS)

    def test_error_response_when_data_is_none(self):
        """When data is None, should return error status."""
        r = response(None)
        self.assertEqual(r.status_code, Status.BAD_REQUEST)
        self.assertEqual(r.headers['Message'], Message.ERROR)

    def test_no_content_response(self):
        """NO_CONTENT status should work even with None data."""
        r = response(None, status=Status.NO_CONTENT)
        self.assertEqual(r.status_code, Status.NO_CONTENT)

    def test_token_in_response(self):
        """Token should be set in response headers."""
        r = response({'data': 1}, token='test_token')
        self.assertEqual(r.headers['Token'], 'test_token')

    def test_no_token_when_none(self):
        """Token should not be in headers when None."""
        r = response({'data': 1})
        self.assertNotIn('Token', r.headers)


class ConvertToWebpTestCase(TestCase):
    """Tests for image conversion."""

    def test_convert_invalid_file(self):
        """Converting a non-image file should return stem without crashing."""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
            f.write(b'not an image')
            f.flush()
            result = convert_to_webp(f.name)
            self.assertIsNotNone(result)
            os.unlink(f.name)
