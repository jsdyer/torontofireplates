"""Prepare reviewed historical crops from the two public-domain LAC atlas PDFs.

Install Pillow, PyMuPDF and numpy for this optional archival preparation step.
Coordinates are pixels on a scan normalized to 1000 pixels wide. Each pair of
tie points identifies the same printed feature on the 1884 and 1890 sheets.
"""
import argparse
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen

import fitz
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def prepare(cache):
    index = json.loads((ROOT / 'data/plates.json').read_text())
    cache.mkdir(parents=True, exist_ok=True)
    for year, entry in index['editions'].items():
        pdf = cache / f'{year}.pdf'
        if not pdf.exists():
            request = Request(entry['pdf'], headers={'User-Agent': 'CoolCode historical map viewer (coolcode.ca)'})
            with urlopen(request, timeout=120) as response:
                contents = response.read()
            if hashlib.sha256(contents).hexdigest() != entry['sha256']:
                raise ValueError(f'{year} download differs from the reviewed edition')
            pdf.write_bytes(contents)
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError(f'{year} PDF differs from the reviewed edition')

    @lru_cache(maxsize=2)
    def scan(year, page):
        with fitz.open(cache / f'{year}.pdf') as doc:
            objects = doc[page - 1].get_images()
            if len(objects) != 1:
                raise ValueError(f'Unexpected scan objects on {year} PDF page {page}')
            data = doc.extract_image(objects[0][0])['image']
        return Image.open(io.BytesIO(data)).convert('RGB')

    def extract(im, box, matrix, width=1440):
        x, y, right, bottom = box
        step = (right - x) / width
        height = round((bottom - y) / step)
        coefficients = matrix @ np.array([[step, 0, x], [0, step, y], [0, 0, 1]])
        coefficients *= im.width / 1000
        return im.transform((width, height), Image.Transform.AFFINE,
                            coefficients.ravel(), resample=Image.Resampling.BICUBIC)

    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        for place in index['places']:
            anchors = np.array(place['anchors'])
            original = np.column_stack((anchors[:, :2], np.ones(len(anchors))))
            fit, _, rank, _ = np.linalg.lstsq(original, anchors[:, 2:], rcond=None)
            errors = np.linalg.norm(original @ fit - anchors[:, 2:], axis=1)
            if rank != 3 or max(errors) > 8:
                raise ValueError(f"{place['slug']}: inspect alignment, residuals {errors.round(1)}")
            print(place['slug'], 'maximum tie-point residual at 1000 px:', round(max(errors), 1))
            for year, page, transform in zip(index['editions'], place['pages'], (np.eye(2, 3), fit.T)):
                im = extract(scan(year, page), place['crop'], transform)
                im.save(directory / f"{place['slug']}-{year}.webp", quality=87, method=6)
            if detail := place.get('detail'):
                im = extract(scan(detail['year'], detail['page']), detail['crop'], np.eye(2, 3), width=1080)
                im.save(directory / f"{place['slug']}-detail.webp", quality=87, method=6)
        out = ROOT / 'web/maps'
        out.mkdir(exist_ok=True)
        for path in directory.iterdir():
            (out / path.name).write_bytes(path.read_bytes())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache', type=Path, help='Directory for the two archival PDF downloads')
    prepare(parser.parse_args().cache)
