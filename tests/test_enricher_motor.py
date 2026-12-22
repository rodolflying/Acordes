"""Tests del motor de enricher.py: clasifica, junta las fuentes y guarda sin perder lo que ya había (sin red).

Los nombres de los marcadores se prueban en test_enricher.py.
Correr desde la raíz del proyecto:  python -m pytest tests
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import enricher  # noqa: E402

FIX_YOU = {'name': 'Fix You - Coldplay - Cifra Club', 'url': 'https://www.cifraclub.com/coldplay/fix-you/', 'folder': 'Acordes'}
TOXICITY = {'name': 'Toxicity - System of a Down - Cifra Club', 'url': 'https://www.cifraclub.com/system-of-a-down/toxicity/', 'folder': 'Acordes'}
LLM = {'mood': 'Melancólico', 'theme': 'Amor', 'energy': 'Baja', 'year': 2004}


@pytest.fixture
def offline(monkeypatch, tmp_path):
    """Las fuentes de internet, falsas, y los archivos en una carpeta temporal (nunca los del proyecto)."""
    monkeypatch.setattr(enricher.time, 'sleep', lambda s: None)
    monkeypatch.setattr(enricher, 'fetch_lastfm_tags', lambda artist, title: ['rock', 'sad'])
    monkeypatch.setattr(enricher, 'fetch_lastfm_info', lambda artist, title: {'tags': ['sad', 'britpop'], 'listeners': 10, 'playcount': 20})
    monkeypatch.setattr(enricher, 'fetch_musicbrainz_metadata', lambda artist, title: {'year': 2005, 'country': 'GB', 'genres': []})
    monkeypatch.setattr(enricher, 'classify_with_llm', lambda artist, title, tags: dict(LLM))
    monkeypatch.setattr(enricher, '__file__', str(tmp_path / 'enricher.py'))  # de aquí sale la carpeta del cliente
    monkeypatch.setattr(enricher, 'ENRICHED_FILE', tmp_path / 'enriched_songs.json')
    monkeypatch.setattr(enricher, 'SONGS_FILE', tmp_path / 'songs.json')
    return tmp_path


def bookmarks(tmp_path, *songs):
    folder = {'type': 'folder', 'name': 'Acordes', 'children': [{'type': 'url', 'name': s['name'], 'url': s['url']} for s in songs]}
    (tmp_path / 'songs.json').write_text(json.dumps({'type': 'folder', 'name': 'Raíz', 'children': [folder]}), encoding='utf-8')


def test_every_category_the_heuristic_gives_exists():
    for tags in ([], ['sad'], ['happy'], ['punk'], ['love songs'], ['epic'], ['80s'], ['breakup'], ['travel'], ['dance'], ['political'], ['chill']):
        c = enricher._fallback_classify(tags)
        assert c['mood'] in enricher.MOODS and c['theme'] in enricher.THEMES and c['energy'] in enricher.ENERGIES, tags


@pytest.mark.parametrize('tags, expected', [
    ([], ('Reflexivo', 'Existencial', 'Media')),
    (['Melancholic', 'breakup', 'acoustic'], ('Melancólico', 'Desamor', 'Baja')),
    (['punk', 'political'], ('Enérgico', 'Protesta', 'Alta')),
])
def test_heuristic_reads_the_tags(tags, expected):
    c = enricher._fallback_classify(tags)
    assert (c['mood'], c['theme'], c['energy']) == expected


def test_a_category_written_differently_finds_its_own():
    moods = list(enricher.MOODS)
    assert enricher._closest_category('muy melancólico', moods) == 'Melancólico'
    assert enricher._closest_category('épic', moods) == 'Épico'
    assert enricher._closest_category('', moods) == moods[0]


def test_answer_of_the_model_is_checked(monkeypatch):
    if not hasattr(enricher, 'qwen'):
        pytest.skip('esta versión de enricher.py todavía no usa qwen.py')
    answer = '```json\n{"mood": "nostálgico", "theme": "Amor", "energy": "altísima", "year": "1995", "genre": "Rock", "country": "Chile"}\n```'
    monkeypatch.setattr(enricher, 'QWEN_API_KEY', 'x')
    monkeypatch.setattr(enricher.qwen, 'chat', lambda *a, **k: (answer, 'qwen-de-prueba'))
    c = enricher.classify_with_llm('Los Tres', 'Amor violento', [])
    assert (c['mood'], c['theme'], c['energy'], c['year'], c['genre'], c['country']) == ('Nostálgico', 'Amor', 'Media', 1995, 'rock', None)


def test_a_model_that_fails_leaves_the_heuristic(monkeypatch):
    if not hasattr(enricher, 'qwen'):
        pytest.skip('esta versión de enricher.py todavía no usa qwen.py')

    def fails(*a, **k):
        raise RuntimeError('sin cuota')
    monkeypatch.setattr(enricher, 'QWEN_API_KEY', 'x')
    monkeypatch.setattr(enricher.qwen, 'chat', fails)
    assert enricher.classify_with_llm('X', 'Y', ['punk'])['mood'] == 'Enérgico'
    with pytest.raises(RuntimeError):
        enricher.classify_with_llm('X', 'Y', ['punk'], strict=True)


def test_a_song_joins_its_sources(offline):
    song = enricher.enrich_song(FIX_YOU)
    assert (song['artist'], song['title'], song['source']) == ('Coldplay', 'Fix You', 'Cifra Club')
    assert (song['mood'], song['theme'], song['energy']) == ('Melancólico', 'Amor', 'Baja')
    assert song['mood_emoji'] == enricher.MOODS['Melancólico']
    assert song['year'] == 2005  # MusicBrainz manda sobre el modelo
    assert song['lastfm_tags'] == ['rock', 'sad', 'britpop']  # sin repetir
    assert song['genre'] == 'rock'


def test_a_bookmark_with_a_useless_name_uses_its_address(offline):
    song = enricher.enrich_song({'name': 'acordes.lacuerda.net', 'url': 'https://acordes.lacuerda.net/maluma/admv', 'folder': 'Acordes'})
    assert (song['artist'], song['title']) == ('Maluma', 'Admv')


def test_only_new_songs_are_processed_and_the_rest_stays(offline):
    done = {'artist': 'Coldplay', 'title': 'Fix You', 'mood': 'Épico', 'youtube_video': {'id': 'abc'}}
    (offline / 'enriched_songs.json').write_text(json.dumps({'last_enriched': None, 'songs': {FIX_YOU['url']: done}}), encoding='utf-8')
    bookmarks(offline, FIX_YOU, TOXICITY, {'name': 'Una receta', 'url': 'https://example.com/receta'})
    enricher.enrich_all()
    for file in (offline / 'enriched_songs.json', offline / 'client' / 'public' / 'enriched_songs.json'):
        songs = json.loads(file.read_text(encoding='utf-8'))['songs']
        assert set(songs) == {FIX_YOU['url'], TOXICITY['url']}  # la receta no es una canción
        assert songs[FIX_YOU['url']] == done


def test_one_song_that_fails_does_not_stop_the_others(offline, monkeypatch):
    def tags(artist, title):
        if title == 'Fix You':
            raise RuntimeError('sin conexión')
        return []
    monkeypatch.setattr(enricher, 'fetch_lastfm_tags', tags)
    bookmarks(offline, FIX_YOU, TOXICITY)
    songs = enricher.enrich_all()['songs']
    assert set(songs) == {TOXICITY['url']}  # la que falló queda para la próxima corrida
