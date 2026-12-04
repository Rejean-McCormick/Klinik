"""Render all six chapters in one movie using the installed Visite Studio engine."""
from __future__ import annotations
import argparse
import copy
from datetime import datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import shutil
import sys
import tempfile
import threading
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parent

class EmptyLibrary:
    def apps(self):
        return {}

class ReplayHandler(SimpleHTTPRequestHandler):
    def list_directory(self, path):
        self.send_error(403)
    def log_message(self, fmt, *args):
        pass


def load_project(studio: Path):
    sys.path.insert(0, str(studio.resolve()))
    from packs import parse_pack
    from library import validate_app, validate_project
    apps, chapters = parse_pack(ROOT / 'Visite-Studio-Grande-Visite-Klinik.zip', EmptyLibrary())
    chapters.sort(key=lambda ch: ch['id'])
    if len(apps) != 1 or [ch['id'] for ch in chapters] != [f'klinik-grande-visite-{i:02d}' for i in range(1, 7)]:
        raise ValueError('Expected the original six-chapter Klinik visit.')
    app = copy.deepcopy(apps[0])
    project = copy.deepcopy(chapters[0])
    project.update(id='klinik-grande-visite-complete', title='Grande visite Klinik — Pathos', status='ready', guided_reading=False, scenes=[])
    for chapter in chapters:
        for scene in chapter['scenes']:
            scene = copy.deepcopy(scene)
            name = urlsplit(scene['url']).path.lstrip('/')
            if not re.fullmatch(r'scene-\d{2}-\d{2}\.html', name) or not (ROOT / 'web' / name).is_file():
                raise ValueError(f'Missing replay page: {name}')
            project['scenes'].append(scene)
    if len(project['scenes']) != 24:
        raise ValueError('Expected 24 scenes.')
    validate_app(app)
    validate_project(project, {app['id']: app})
    return app, project


def render_all(studio: Path, output: Path):
    app, project = load_project(studio)
    from engine import render
    output.mkdir(parents=True, exist_ok=True)
    name = 'Klinik-Grande-Visite-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + uuid4().hex[:6]
    # Isolated ephemeral server: no existing port or live Klinik session required.
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(ReplayHandler, directory=str(ROOT / 'web'))) as server:
        base = f'http://127.0.0.1:{server.server_port}'
        app['url'] = base + '/'
        for sc in project['scenes']:
            sc['url'] = base + urlsplit(sc['url']).path
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            print('Rendering 24 scenes into one Full HD MP4 with Visite Studio.', flush=True)
            with tempfile.TemporaryDirectory(prefix='klinik-mp4-', dir=output) as work:
                movie = render(project, {app['id']: app}, Path(work))
                if not movie.is_file() or movie.stat().st_size < 1000:
                    raise RuntimeError('Visite Studio did not return a complete MP4.')
                # Keep optional subtitles and native production metadata beside the movie.
                for file in sorted(Path(work).glob(movie.stem + '*')):
                    suffix = file.name[len(movie.stem):]
                    shutil.move(str(file), str(output / (name + suffix)))
            print(f'MP4: {output / (name + ".mp4")}', flush=True)
            return output / (name + '.mp4')
        finally:
            server.shutdown()
            thread.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--studio', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path.home() / 'Downloads')
    args = parser.parse_args()
    render_all(args.studio, args.output)

if __name__ == '__main__':
    main()
