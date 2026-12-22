"""
hojas_propias.py — Pone en la página las hojas hechas por nosotros (no bajadas de Cifra Club ni LaCuerda).

hojas_propias.json las guarda: {url: {artista, titulo, video: {id, title}, content, puntos}}. Las escribe
experiments/gp_tabs/hoja_desde_tab.py --pagina <url>, desde una tablatura Guitar Pro calzada con el audio,
y hoja_desde_audio.py, desde el audio solo cuando no hay tablatura a mano.
"puntos" dice cuándo suena cada renglón y cada acorde en ese video; lo usa lyrics_sync.py.

La url es la de la canción en la página: su marcador si ya está en el repertorio, o
https://acordate.pages.dev/cancion/<artista>/<titulo>/ si es nueva. Una nueva entra al repertorio
anotándola en pedidos.json con estado "encontrada" y esa url.

Uso:
    python hojas_propias.py      # también lo corre preload_chords.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).parent
PUBLIC = ROOT / 'client' / 'public'
OWN_FILE = ROOT / 'hojas_propias.json'


def main():
    if not OWN_FILE.exists():
        return
    own = json.loads(OWN_FILE.read_text(encoding='utf-8'))

    path = PUBLIC / 'preloaded_songs.json'
    preloaded = json.loads(path.read_text(encoding='utf-8'))
    for url, sheet in own.items():
        preloaded[url] = {'source': 'Acordate', 'content': sheet['content']}
    path.write_text(json.dumps(preloaded, ensure_ascii=False), encoding='utf-8')

    # El video de la canción, para las que no tienen karaoke
    path = PUBLIC / 'backing_tracks.json'
    tracks = json.loads(path.read_text(encoding='utf-8'))['backing_tracks'] if path.exists() else {}
    for path in (ROOT / 'enriched_songs.json', PUBLIC / 'enriched_songs.json'):
        if not path.exists():
            continue
        enriched = json.loads(path.read_text(encoding='utf-8'))
        for url, sheet in own.items():
            if url in enriched['songs'] and url not in tracks:
                enriched['songs'][url]['youtube_video'] = {**sheet['video'], 'original': True}
        path.write_text(json.dumps(enriched, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Hojas propias en la página: {len(own)}')


if __name__ == '__main__':
    main()
