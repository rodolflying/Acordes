"""Los archivos recortados que baja la página (catalogo.json, formas.json) dan lo mismo que los datos completos de client/public.

Corre con node el mismo código que usa el sitio (client/src/catalog.js). Desde la raíz del proyecto:  python -m pytest tests
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CODE = """
import { readFileSync } from 'node:fs';
import { buildSongs, pickBest, siteCatalog, chordShapes } from './client/src/catalog.js';
import { findChordShape } from './client/src/ChordUtils.js';
const read = file => JSON.parse(readFileSync(`client/public/${file}`, 'utf-8'));
const [songs, enriched, tracks, points] = [read('songs.json'), read('enriched_songs.json').songs, read('backing_tracks.json').backing_tracks, read('sync_points.json')];
const same = song => JSON.stringify(Object.entries(song).filter(([, v]) => v !== null).sort());
const best = pickBest(buildSongs(songs, enriched), tracks, points).map(same);
const site = JSON.parse(JSON.stringify(siteCatalog(songs, enriched, tracks, points)));
const shown = site.songs.filter(s => !s.repetida).map(same);

const db = read('chords_db.json');
const small = JSON.parse(JSON.stringify(chordShapes(db)));
const drawing = shape => shape && JSON.stringify([shape.pos.frets, shape.pos.baseFret, shape.pos.barres || [], shape.note]);
const names = new Set(Object.values(read('preloaded_songs.json')).flatMap(s => [...(s.content || '').matchAll(/<span class="chord">([^<]+)</g)].map(m => m[1])));
console.log(JSON.stringify({
  cards: best.length, sameCards: JSON.stringify(best) === JSON.stringify(shown),
  sameTracks: Object.keys(tracks).every(url => Object.keys(tracks[url]).every(v => tracks[url][v].id === site.tracks[url][v].id)),
  chords: names.size, otherDrawing: [...names].filter(n => drawing(findChordShape(db, n)) !== drawing(findChordShape(small, n))),
}));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='sin node')
def test_the_trimmed_data_shows_the_same():
    r = subprocess.run(['node', '--input-type=module', '-'], input=CODE, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=60)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d['cards'] > 300 and d['sameCards'] and d['sameTracks']
    assert d['chords'] > 300 and d['otherDrawing'] == []


def test_every_song_in_another_key_has_a_sheet_and_a_track():
    read = lambda f: json.loads((ROOT / 'client' / 'public' / f).read_text(encoding='utf-8'))
    tones, sheets, tracks = read('tonos_video.json'), read('preloaded_songs.json'), read('backing_tracks.json')['backing_tracks']
    for url, tone in tones.items():
        assert url in sheets and url in tracks
        assert tone['semitonos'] and -6 <= tone['semitonos'] <= 5 and 0 <= tone['cejilla'] <= 11
