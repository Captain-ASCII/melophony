"""Convert a Melophony data backup into Django fixtures.

Place the exported ``files.json``, ``artists.json``, ``tracks.json`` and
``playlists.json`` files in ``Server/data/`` first, then run this script from
the ``Server/`` directory.  The generated ``*_fixture.json`` files can be
loaded with ``python manage.py loaddata <fixture>``.

Create the destination user beforehand and set its id below (default: 1).
"""

import json

# First create a user to begin importing the back-up data.
# With sqlite3, browse db data to get the user ID, it should be assigned in the following field
USER = 1

def prepare_fixture(data_type, create_record):
    with open(f"data/{data_type}.json", "r") as input_data:
        records = []
        input_records  = json.load(input_data)
        for record_id, data in input_records.items():
            records.append(create_record(int(record_id), data))

        with open(f"data/{data_type}_fixture.json", "w") as result_file:
            json.dump(records, result_file)


def create_file_record(file_id, data):
    return {
        "model": "melophony.file",
        "pk": file_id,
        "fields": {
            "fileId": data["fileId"],
            "state": data["state"]
        }
    }

def create_artist_record(artist_id, data):
    return {
        "model": "melophony.artist",
        "pk": artist_id,
        "fields": {
            "imageName": data["imageName"] if "imageName" in data else "",
            "imageUrl": data["imageUrl"] if "imageUrl" in data else "",
            "name": data["name"],
            "lastModification": "",
            "user": USER
        }
    }

def create_track_record(track_id, data):
    return {
        "model": "melophony.track",
        "pk": track_id,
        "fields": {
            "file": data["file"],
            "artists": data["artists"],
            "creationDate": data["creationDate"],
            "duration": data["duration"],
            "endTime": data["endTime"],
            "id": data["id"],
            "lastPlay": data["lastPlay"],
            "playCount": data["playCount"],
            "progress": data["progress"],
            "rating": data["rating"],
            "startTime": data["startTime"],
            "title": data["title"],
            "user": USER
        }
    }

def create_playlist_record(playlist_id, data):
    return {
        "model": "melophony.playlist",
        "pk": playlist_id,
        "fields": {
            "imageName": data["imageName"] if "imageName" in data else "",
            "imageUrl": data["imageUrl"] if "imageUrl" in data else "",
            "name": data["name"],
            "tracks": data["tracks"],
            "user": USER
        }
    }

prepare_fixture("files", create_file_record)
prepare_fixture("artists", create_artist_record)
prepare_fixture("tracks", create_track_record)
prepare_fixture("playlists", create_playlist_record)
