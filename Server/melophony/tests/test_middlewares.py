from django.test import Client, SimpleTestCase, override_settings


class CORSMiddlewareTestCase(SimpleTestCase):

    def setUp(self):
        self.client = Client()

    def preflight(self, origin):
        return self.client.options(
            '/api/artist',
            HTTP_ORIGIN=origin,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET',
        )

    @override_settings(DEBUG=True, ALLOWED_HOSTS=['testserver'])
    def test_debug_allows_only_local_origins(self):
        for origin in [
            'http://localhost:1958',
            'http://127.0.0.1:1958',
            'http://[::1]:1958',
            'http://192.168.1.50:1958',
            'http://localhost:3000',
        ]:
            response = self.preflight(origin)
            self.assertEqual(response['Access-Control-Allow-Origin'], origin)
            self.assertEqual(response['Vary'], 'Origin')
            self.assertIn('Authorization', response['Access-Control-Allow-Headers'])

    @override_settings(DEBUG=True, ALLOWED_HOSTS=['testserver'])
    def test_debug_rejects_public_origins(self):
        for origin in ['https://evil.example', 'http://evil.example:1958', 'https://melophony.ddns.net']:
            response = self.preflight(origin)
            self.assertNotIn('Access-Control-Allow-Origin', response)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=['testserver', 'melophony.ddns.net'])
    def test_production_only_allows_configured_origin(self):
        response = self.preflight('http://localhost:1958')
        self.assertEqual(response['Access-Control-Allow-Origin'], 'https://melophony.ddns.net')
