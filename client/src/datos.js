// The data the site downloads. The built site has it cut into small files, written by scripts/song-pages.mjs:
//   catalogo.json      the list of songs, ready to show
//   hojas/<name>.json  one song's sheet and the seconds at which each line is sung
//   formas.json        the chord diagrams
// `npm run dev` builds the same three from the raw files of public/, which the Python scripts write
import { siteCatalog, siteSheet, sheetFile } from './catalog';

const { DEV, BASE_URL } = import.meta.env;

const json = async file => {
  const res = await fetch(`${BASE_URL}${file}`);
  if (!res.ok) throw new Error(`${file}: ${res.status}`);
  return res.json();
};

export const loadCatalog = async () => {
  if (!DEV) return json('catalogo.json');
  const [songs, enriched, tracks, points, blocked] = await Promise.all(
    ['songs.json', 'enriched_songs.json', 'backing_tracks.json', 'sync_points.json', 'videos_bloqueados.json'].map(json));
  return siteCatalog(songs, enriched.songs, tracks.backing_tracks, points, blocked.videos);
};

// null when the song has no sheet
export const loadSheet = async url => {
  if (!DEV) return json(`hojas/${sheetFile(url)}.json`).catch(() => null);
  const [sheets, points, tones, fixes] = await Promise.all(
    ['preloaded_songs.json', 'sync_points.json', 'tonos_video.json', 'correcciones.json'].map(json));
  return sheets[url] ? siteSheet(sheets[url], points[url], tones[url], fixes[url]) : null;
};

export const loadChordShapes = () => json(DEV ? 'chords_db.json' : 'formas.json');
