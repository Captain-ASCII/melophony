# coding=utf-8

from ipaddress import ip_address
from urllib.parse import urlparse

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import redirect

from melophony.constants import Message
from melophony.utils import get_configuration

HOSTNAME = get_configuration('hostname', 'localhost')


def _is_dev_origin(origin):
    """Only allow loopback/private origins while running in debug mode.

    Even if DEBUG were accidentally enabled on a public server, a random
    external website could not read API responses through CORS.
    """
    try:
        parsed = urlparse(origin)
    except ValueError:
        return False

    if parsed.scheme != 'http' or not parsed.hostname:
        return False
    if parsed.hostname in ('localhost', HOSTNAME):
        return True

    try:
        address = ip_address(parsed.hostname)
    except ValueError:
        return False
    return address.is_loopback or address.is_private


class RedirectMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith('/api') or settings.DEBUG:
            return self.get_response(request)
        else:
            hostname = request.get_host().split(':')[0]
            port = ':1958' if settings.DEBUG else ''
            return redirect(f'{request.scheme}://{hostname}{port}/public/index.html')


class CORSMiddleware:
    ALLOWED_METHODS = ['GET', 'POST', 'PATCH', 'DELETE', 'OPTIONS']
    ALLOWED_RESPONSE_HEADERS = ['Message', 'Token']

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = HttpResponse() if request.method == 'OPTIONS' else self.get_response(request)
        response['allow'] = ','.join(CORSMiddleware.ALLOWED_METHODS)
        response['Access-Control-Allow-Headers'] = "Authorization, Content-Type, Accept"
        if settings.DEBUG:
            # The dev server can be reached from any local/private origin
            # (localhost, 127.0.0.1, a LAN ip, any port). Reflect only those.
            origin = request.headers.get('Origin')
            if origin and _is_dev_origin(origin):
                response['Access-Control-Allow-Origin'] = origin
                response['Vary'] = 'Origin'
        else:
            response['Access-Control-Allow-Origin'] = f"https://{HOSTNAME}"
        response['Access-Control-Allow-Methods'] = ','.join(CORSMiddleware.ALLOWED_METHODS)
        response['Access-Control-Expose-Headers'] = ','.join(CORSMiddleware.ALLOWED_RESPONSE_HEADERS)
        return response


class MessageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if 'Message' not in response:
            message = Message.SUCCESS
            if response.status_code == 404:
                message = Message.NOT_FOUND

            response['Message'] = message
        return response