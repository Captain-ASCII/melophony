# coding=utf-8

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import redirect

from melophony.constants import Message
from melophony.utils import get_configuration

HOSTNAME = get_configuration('hostname', 'localhost')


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
            # In development the front-end can be reached from many origins
            # (localhost, 127.0.0.1, a LAN ip, another port...). Reflect the
            # requesting origin so preflight checks succeed in every case.
            origin = request.headers.get('Origin')
            response['Access-Control-Allow-Origin'] = origin or f"http://{HOSTNAME}:1958"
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