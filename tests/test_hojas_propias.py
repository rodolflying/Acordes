"""Tests de hojas_propias.py: las hojas hechas desde una tablatura llegan a la página y nadie las pisa (sin red).

Correr desde la raíz del proyecto:  python -m pytest tests
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import complete_chords  # noqa: E402
import hojas_propias  # noqa: E402
import lyrics_sync  # noqa: E402
import pedidos  # noqa: E402
from enricher import detect_source, parse_song_name  # noqa: E402

NUEVA = 'https://acordate.pages.dev/cancion/saosin/seven-years/'
CON_KARAOKE = 'https://www.cifraclub.com/tronic/otra-vez/'
# La segunda línea no trae acordes: en estas hojas significa que sigue el mismo
CONTENT = '<span class="chord">Dm</span>\nuna línea de letra\n\nuna línea de letra'


@pytest.fixture
def root(tmp_path, monkeypatch):
    public = tmp_path / 'client' / 'public'
    public.mkdir(parents=True)

    def write(path, data):
        path.write_text(json.dumps(data), encoding='utf-8')

    hoja = {'artista': 'A', 'titulo': 'T', 'content': CONTENT, 'puntos': [[1.0, 1, [[0, 1.0]]]]}
    write(tmp_path / 'hojas_propias.json', {NUEVA: {**hoja, 'video': {'id': 'original', 'title': 'T'}},
                                            CON_KARAOKE: {**hoja, 'video': {'id': 'karaoke', 'title': 'T'}}})
    write(public / 'preloaded_songs.json', {CON_KARAOKE: {'source': 'CifraClub', 'content': 'solo tablatura'}, 'otra': {'content': 'x'}})
    write(public / 'backing_tracks.json', {'backing_tracks': {CON_KARAOKE: {'Karaoke': {'id': 'karaoke'}}}})
    write(public / 'enriched_songs.json', {'songs': {u: {'artist': 'A', 'title': 'T'} for u in (NUEVA, CON_KARAOKE)}})
    for module in (hojas_propias, lyrics_sync, complete_chords):
        monkeypatch.setattr(module, 'PUBLIC', public)
        monkeypatch.setattr(module, 'ROOT', tmp_path)
        monkeypatch.setattr(module, 'OWN_FILE', tmp_path / 'hojas_propias.json', raising=False)
    for name in ('CACHE_FILE', 'OFFSETS_FILE', 'ALIGNED_FILE', 'KARAOKE_FILE'):
        monkeypatch.setattr(lyrics_sync, name, tmp_path / f'{name}.json')
    monkeypatch.setattr(lyrics_sync, '_get_json', lambda url: None)
    return tmp_path


def read(root, name):
    return json.loads((root / 'client' / 'public' / name).read_text(encoding='utf-8'))


def test_own_sheets_replace_the_downloaded_one_and_stay_as_written(root):
    hojas_propias.main()
    complete_chords.main(use_audio=False)
    sheets = read(root, 'preloaded_songs.json')
    assert sheets[NUEVA] == sheets[CON_KARAOKE] == {'source': 'Acordate', 'content': CONTENT}
    assert sheets['otra']['content'] == 'x'


def test_the_songs_own_video_is_only_for_songs_without_karaoke(root):
    hojas_propias.main()
    songs = read(root, 'enriched_songs.json')['songs']
    assert songs[NUEVA]['youtube_video'] == {'id': 'original', 'title': 'T', 'original': True}
    assert 'youtube_video' not in songs[CON_KARAOKE]


def test_own_times_are_used_only_with_the_video_they_were_made_with(root):
    hojas_propias.main()
    lyrics_sync.generate_sync_points()
    assert set(read(root, 'sync_points.json')) == {NUEVA, CON_KARAOKE}
    tracks = root / 'client' / 'public' / 'backing_tracks.json'
    tracks.write_text(json.dumps({'backing_tracks': {u: {'Karaoke': {'id': 'uno nuevo'}} for u in (NUEVA, CON_KARAOKE)}}), encoding='utf-8')
    lyrics_sync.generate_sync_points()
    assert read(root, 'sync_points.json') == {}


def test_a_new_songs_card_names_our_site():
    name = pedidos.card_name({'artista': 'Saosin', 'titulo': 'Seven Years', 'url': NUEVA})
    assert name == 'Seven Years - Saosin - Acordate'
    assert parse_song_name(name) == ('Saosin', 'Seven Years')
    assert detect_source(NUEVA) == 'Acordate'
