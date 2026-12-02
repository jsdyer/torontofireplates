import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from xml.etree import ElementTree
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import ROOT, build, metadata


class BuildTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for path in ('web', 'data'):
            shutil.copytree(ROOT / path, self.root / path)
        for path in ('tool.json', 'README.md'):
            shutil.copyfile(ROOT / path, self.root / path)
        self.path = self.root / 'data/plates.json'
        self.index = json.loads(self.path.read_text())

    def test_sources_images_routes_and_search_metadata(self):
        build(self.root)
        out = self.root / 'dist'
        sitemap = ElementTree.parse(out / 'sitemap.xml')
        urls = [e.text for e in sitemap.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        self.assertEqual(len(urls),len(self.index['places'])+2)
        for place in self.index['places']:
            path = 'results/' + place['slug'] + '/'
            url = 'https://coolcode.ca/torontofireplates/' + path
            self.assertIn(url,urls)
            html = (out / path / 'index.html').read_text()
            self.assertIn(f'rel="canonical" href="{url}"',html)
            self.assertIn('aria-current="page" href="../../'+path+'"',html)
            self.assertIn('/assets/tool-metrics.js', html)
            self.assertIn('Public-domain scan and reuse details',html)
            self.assertNotIn('%%', html)
            self.assertNotIn('{{', html)
            for (year, edition), number in zip(self.index['editions'].items(), place['pages']):
                self.assertIn(f'{edition["pdf"]}#page={number}',html)
                self.assertTrue((out / 'maps' / f'{place["slug"]}-{year}.webp').is_file())
        self.assertFalse((out / 'data/plates.json').exists())

    def test_another_verified_place_can_be_added(self):
        place = dict(self.index['places'][0], slug='test-location', title='New location & excerpt')
        self.index['places'].append(place)
        self.path.write_text(json.dumps(self.index))
        for year in self.index['editions']:
            folder = self.root / 'web/maps'
            shutil.copyfile(folder / f'front-street-rail-yards-{year}.webp',folder / f'test-location-{year}.webp')
        build(self.root)
        self.assertIn('New location &amp; excerpt', (self.root / 'dist/results/test-location/index.html').read_text())
        self.assertIn('test-location/', (self.root / 'dist/results/index.html').read_text())

    def test_invalid_or_incomplete_inputs_preserve_the_last_good_output(self):
        build(self.root)
        output = self.root / 'dist/index.html'
        existing = output.read_bytes()
        for slug in ('../elsewhere', self.index['places'][1]['slug'], 'missing-scans'):
            self.index['places'][0]['slug'] = slug
            self.path.write_text(json.dumps(self.index))
            with self.assertRaises(ValueError):
                build(self.root)
            self.assertEqual(output.read_bytes(),existing)

    def test_metadata_requires_a_real_source_and_guide(self):
        (self.root / 'README.md').write_text('# Example')
        with self.assertRaisesRegex(ValueError,'README note'):
            metadata(self.root)
