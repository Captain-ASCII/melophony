
import json
import logging
import sys
import threading
import uuid

from django.db import connection as db_connection
from rest_framework import viewsets

from melophony.constants import Status, Message
from melophony.models import Artist, Track, File
from melophony.permissions import IsOwnerOfInstance
from melophony.serializers import TrackSerializer

from melophony.views.file_views import create_file_object
from melophony.views.utils import get_required_provider, add_file_with_provider, perform_update
from melophony.views.utils import response, set_many_to_many

# How long the create response will wait for the file/extra-info pipeline to
# complete before returning a partial response. Long downloads (e.g. YouTube)
# keep running in a daemon thread; the React client polls for updates.
TIMEOUT_BEFORE_CREATION_IN_PROGRESS_RESPONSE = 2

# Django's TestCase wraps each test in a transaction that holds SQLite's
# database-level write lock. A worker thread on a separate connection cannot
# write under that lock, so during tests we run the file pipeline inline.
_RUNNING_TESTS = 'test' in sys.argv or any('pytest' in arg for arg in sys.argv)


class TrackViewSet(viewsets.ModelViewSet):
    queryset = Track.objects.all()
    serializer_class = TrackSerializer
    permission_classes = [IsOwnerOfInstance]

    def get_queryset(self):
        return Track.objects.filter(user=self.request.user)

    def create(self, request):
        data = None
        contentType = request.headers.get('Content-Type')
        if contentType is not None and contentType.startswith('multipart/form-data'):
            track_request = json.loads(request.POST['json']) if 'json' in request.POST else None
            data = request.FILES['data'] if 'data' in request.FILES else None
        else:
            track_request = request.data

        provider, message, status = get_required_provider(track_request)
        if provider is None:
            return response(err_status=status, err_message=message)

        file_id = str(uuid.uuid4())
        logging.info(f"Add file through provider: {provider}")

        # The File record is created before starting the provider download so
        # the client always gets a usable file id in the creation response.
        file = create_file_object({'fileId': file_id, 'state': File.FILE_STATE.INITIAL})

        track_info = {
            'title': track_request['title'] if 'title' in track_request else 'Default title',
            'file_id': file.id,
            'duration': track_request['duration'] if 'duration' in track_request else 0,
            'startTime': 0,
            'endTime': track_request['duration'] if 'duration' in track_request else 0,
            'playCount': 0,
            'rating': 0,
            'progress': 0,
        }

        created_tracks = []

        def serialize_track(track):
            created_tracks.append(track)
            return self.get_serializer(track).data

        res = create_track(track_request, request.user, track_info, serialize_track)
        track = created_tracks[0]
        # Holder is a single-element list so the worker thread can publish the
        # final response back to the request thread under the join() timeout.
        holder = [res]

        def add_file_and_finalize():
            try:
                success, message, status = add_file_with_provider(provider, file_id, track_request, data)
                if not success:
                    logging.error('Unable to add file for track %s: %s (status %s)', track.id, message, status)
                    file.state = File.FILE_STATE.ERROR
                    file.save(update_fields=['state'])
                    return

                file.state = File.FILE_STATE.AVAILABLE
                file.save(update_fields=['state'])

                track_modifications = {}
                title, duration = provider.get_extra_track_info(track_request, data)
                if title is not None:
                    track_modifications['title'] = title
                if duration is not None:
                    track_modifications['duration'] = duration
                    track_modifications['endTime'] = duration

                if track_modifications:
                    update_track(track, track_modifications, request.user, self.update_fct)
                track.refresh_from_db()
                holder[0] = response(self.get_serializer(track).data, message=Message.CREATED, status=Status.CREATED)
            except Exception as e:
                logging.exception('Unable to finalize track creation: %s', e)
                file.state = File.FILE_STATE.ERROR
                file.save(update_fields=['state'])
            finally:
                db_connection.close()

        if _RUNNING_TESTS:
            add_file_and_finalize()
        else:
            thread = threading.Thread(target=add_file_and_finalize, daemon=True)
            thread.start()
            thread.join(timeout=TIMEOUT_BEFORE_CREATION_IN_PROGRESS_RESPONSE)
        return holder[0]

    def partial_update(self, request, pk):
        return update_track(self.get_object(), request.data, request.user, self.update_fct)

    def update_fct(self, track, modifications):
        return perform_update(self, 'Track updated successfully', track, modifications)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        data = self.get_serializer(instance).data
        self.perform_destroy(instance)
        return response(data, message='Track deleted')

def create_track(creation_request, user, track_data, get_data):
    # Synchronization payloads describe relations with ids, while Django's
    # model constructor expects the `<field>_id` form for foreign keys.
    if 'file' in track_data and isinstance(track_data['file'], int):
        track_data['file_id'] = track_data.pop('file')

    artists = creation_request.pop('artists', None) or []
    artist_name = creation_request.pop('artistName', None)
    if not artists and artist_name:
        artist = Artist.objects.create(name=artist_name, user=user)
        artists = [artist.id]

    track = Track.objects.create(**track_data, user=user)

    if len(artists) > 0:
        set_many_to_many(track.artists, Artist, artists, user)

    return response(get_data(track), message=Message.CREATED, status=Status.CREATED)


def update_track(track, modifications, user, update_fct):
    if 'artists' in modifications:
        try:
            if track is None:
                return response(err_status=Status.NOT_FOUND, err_message='No track found for provided id')
            if not set_many_to_many(track.artists, Artist, modifications['artists'], user):
                return response(err_status=Status.ERROR, err_message='Error while updating track artists')
            del modifications['artists']
        except Exception as e:
            logging.error(e)
            return response(err_status=Status.ERROR, err_message='Error while updating track artists')

    return update_fct(track, modifications)