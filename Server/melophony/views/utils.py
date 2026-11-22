
import logging
import melophony
import os
import requests
import shutil
import uuid

from ipaddress import ip_address
from pathlib import Path
from PIL import Image
from urllib.parse import urlparse

from django.db import transaction
from django.http import HttpResponse, JsonResponse

from melophony.constants import Status, Message
from melophony.track_providers import get_provider

FILES_DIR = os.path.join(os.path.dirname(melophony.__file__), "files")
TRACKS_DIR = 'tracks'

IMAGE_DOWNLOAD_TIMEOUT = 10
IMAGE_MAX_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_IMAGE_CONTENT_TYPES = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}


# Response formatting


def perform_update(viewset, message, instance, data):
    serializer = viewset.get_serializer(instance, data=data, partial=True)
    serializer.is_valid(raise_exception=True)
    viewset.perform_update(serializer)
    return response(serializer.data, message=message)


def response(data=None, status=Status.SUCCESS, err_status=Status.BAD_REQUEST, message=Message.SUCCESS, err_message=Message.ERROR, token=None):
    status = err_status if data is None and status is not Status.NO_CONTENT else status
    message = err_message if data is None and status is not Status.NO_CONTENT else message

    r = JsonResponse(data if data else {})
    r.status_code = status
    r.headers['Message'] = message

    if token is not None:
        r.headers['Token'] = token

    return r


# Providers related methods

def get_required_provider(parameters):
    """
    Request to add a file through the provider associated with providerKey in parameters.
    :param parameters: A dictionary containing the parameters of the request
    :returns: A 3-tuple with the provider found or None, a result message and a status that can be returned to front-end
    """
    if 'providerKey' not in parameters:
        return None, 'providerKey must be provided to identify track provider', Status.BAD_REQUEST

    provider = get_provider(parameters['providerKey'])

    if provider is None:
        return None, 'No provider found for key', Status.NOT_FOUND

    return provider, "Provider found", Status.SUCCESS


def add_file_with_provider(provider, file_id, parameters, data):
    """
    Request to add a file through the provider associated with providerKey in parameters.
    :param file_id: The file identifier that will be used to check or create the track file
    :param parameters: A dictionary containing the parameters of the request
    :param data: A raw bytes object containing the track file data
    :returns: A 3-tuple with a boolean indicating the result, a result message associated, and a more accurate status that can be returned to front-end
    """
    file_path = get_file_path(TRACKS_DIR, file_id, 'm4a')
    if os.path.exists(file_path):
        logging.info('File already downloaded')
        return True, 'File already exists', Status.NO_CONTENT

    success, message = provider.add_file(file_path, parameters, data)
    return success, message, Status.NO_CONTENT if success else Status.BAD_REQUEST


# DB utils methods

def get(o_type, object_id, user):
    try:
        return o_type.objects.get(pk=object_id, user=user)
    except o_type.DoesNotExist:
        return None


def set_many_to_many(main_object_list, related_o_type, related_objects, user):
    try:
        with transaction.atomic():
            main_object_list.clear()
            if len(related_objects) == 0:
                return True

            for related_object_id in related_objects:
                if type(related_object_id) != int or get(related_o_type, related_object_id, user) is None:
                    raise Exception(str(related_o_type.__name__) + ' with id [' + str(related_object_id) + '] does not exist')
                main_object_list.add(related_object_id)
            return True
    except Exception as e:
        logging.error(e)
        return False


# File management


def _validate_path_within_files_dir(path):
    """Ensure that a resolved path is within FILES_DIR to prevent path traversal."""
    resolved = os.path.realpath(path)
    base = os.path.realpath(FILES_DIR)
    if not resolved.startswith(base + os.sep) and resolved != base:
        raise ValueError(f"Path traversal detected: {path}")
    return resolved


def get_file_path(directory, name, extension=None):
    suffix = '.' + extension if extension is not None else ''
    path = os.path.join(FILES_DIR, directory, name + suffix)
    _validate_path_within_files_dir(path)
    return path


def delete_associated_image(instance):
    if instance.imageName is not None:
        try:
            image_path = get_file_path(
                _get_image_directory_for_instance(instance),
                instance.imageName
            )
            if os.path.isfile(image_path):
                os.remove(image_path)
        except ValueError:
            logging.error("Invalid image path for instance %s, skipping deletion", instance)


def _get_image_directory_for_instance(instance):
    """Determine the image directory based on the instance type."""
    from melophony.models import Artist, Playlist
    if isinstance(instance, Artist):
        return 'artist_images'
    elif isinstance(instance, Playlist):
        return 'playlist_images'
    return 'images'


def replace_image(instance, directory, modifications):
    if 'imageUrl' in modifications:
        imageUrl = modifications.get('imageUrl', None)
        if imageUrl != instance.imageUrl:
            delete_associated_image(instance)
            modifications['imageName'] = download_image(directory, imageUrl)
        else:
            del modifications['imageName']

    return modifications


def _is_private_ip(hostname):
    """Check if the hostname resolves to a private/reserved IP (SSRF protection)."""
    try:
        import socket
        addr = socket.gethostbyname(hostname)
        ip = ip_address(addr)
        return ip.is_private or ip.is_reserved or ip.is_loopback
    except (socket.gaierror, ValueError):
        return True


def download_image(directory, image_url):
    if image_url is None or not image_url.startswith('http'):
        logging.error('URL is not usable for download, skipping...')
        return None

    parsed = urlparse(image_url)
    if not parsed.hostname or _is_private_ip(parsed.hostname):
        logging.error('Image URL points to a private/reserved address, skipping...')
        return None

    image_name = str(uuid.uuid4())
    image_path = get_file_path(directory, image_name)
    os.makedirs(os.path.dirname(image_path), exist_ok=True)

    try:
        r = requests.get(image_url, headers={'User-Agent': 'request'}, stream=True, timeout=IMAGE_DOWNLOAD_TIMEOUT)
    except requests.RequestException as e:
        logging.error('Failed to download image: %s', e)
        return None

    if r.status_code != 200:
        logging.info('Image couldn\'t be retrieved (status %d)', r.status_code)
        return None

    content_type = r.headers.get('Content-Type', '')
    if not any(content_type.startswith(ct) for ct in ALLOWED_IMAGE_CONTENT_TYPES):
        logging.error('Downloaded content is not a recognized image type: %s', content_type)
        return None

    r.raw.decode_content = True

    total_size = 0
    with open(image_path, 'wb') as f:
        for chunk in r.iter_content(chunk_size=8192):
            total_size += len(chunk)
            if total_size > IMAGE_MAX_SIZE:
                logging.error('Image too large (> %d bytes), aborting download', IMAGE_MAX_SIZE)
                f.close()
                os.remove(image_path)
                return None
            f.write(chunk)
        logging.info('Image successfully downloaded: %s', image_path)

    logging.info('Convert to WEBP')
    return convert_to_webp(image_path)


def convert_to_webp(source_path):
    source = Path(source_path)
    try:
        image = Image.open(source)
        image.save(source_path, format="webp")
        logging.info('Image successfully converted to WebP: %s', source.stem)
        return source.stem
    except (IOError, OSError) as e:
        logging.error("Unable to convert image %s: %s", source, e)
        return source.stem


def _find_image_path(directory, image_name):
    """Locate an image, whether its stored name includes the .webp suffix or not.

    Legacy images were saved as ``<uuid>.webp`` while newer downloads keep the
    extension-less UUID in database. Both layouts must remain readable.
    """
    candidates = [image_name]
    if not image_name.lower().endswith('.webp'):
        candidates.append(image_name + '.webp')

    for candidate in candidates:
        image_path = get_file_path(directory, candidate)
        if os.path.exists(image_path):
            return image_path
    return None


def get_image(directory, image_name):
    try:
        # An object without image is not an invalid request: the frontend may
        # probe the endpoint for every artist/playlist. Keep the historical
        # 204 response so no HTTP error is reported for a missing picture.
        if not image_name:
            return response(status=Status.NO_CONTENT, message='Invalid path')

        image_path = _find_image_path(directory, image_name)
        if image_path:
            with open(image_path, 'rb') as f:
                ok_response = HttpResponse(f.read(), content_type='image/webp')
                ok_response['Cache-Control'] = 'max-age=31536000'
                return ok_response
        return response(err_status=Status.NOT_FOUND, err_message="Image not found")
    except ValueError:
        logging.error("Invalid image path: %s", image_name)
        return response(err_status=Status.BAD_REQUEST, err_message='Invalid path')
    except IOError:
        logging.error("Error while opening image: %s", image_name)
        return response(err_status=Status.ERROR, err_message=Message.ERROR)
