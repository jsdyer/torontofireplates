# Toronto Fire Plates

[Open the map desk](https://coolcode.ca/torontofireplates/) · [Browse the plate index](https://coolcode.ca/torontofireplates/results/)

Align and inspect Toronto street blocks in Charles E. Goad’s 1884 and March 1890 atlases. Library and Archives Canada holds both source editions. The application serves the reviewed excerpts locally and links each comparison to the complete, public-domain scans and their catalogue records.

<!-- coolcode:guide -->
Start at the Front Street rail yards and slide between editions to follow the freight shed. Select a place, use the edition buttons or arrow keys to move the divider, then zoom both images together and select an area to inspect. Davisville includes a third, larger-scale 1890 plate and the City’s heritage report. The index links to an individual page for every comparison.
<!-- /coolcode:guide -->

## Sources and interpretation

- [1884 atlas and rights statement](https://commons.wikimedia.org/wiki/File:Atlas_of_the_city_of_Toronto_and_suburbs,_1884.pdf), Library and Archives Canada, R6990-415-2-E.
- [March 1890 atlas and rights statement](https://commons.wikimedia.org/wiki/File:Atlas_of_the_city_of_Toronto_and_vicinity,_March_1890.pdf), Library and Archives Canada, R6990-414-0-E.
- [City heritage evaluation of 1984 Yonge Street, page 13](https://www.toronto.ca/legdocs/mmis/2017/te/bgrd/backgroundfile-105072.pdf#page=13).

Each place identifies a pair of actual PDF pages and printed plate numbers. A least-squares affine fit aligns manually reviewed shared features. Paper distortion, changes of draftsmanship and actual changes on the ground introduce local offsets. The maps record what each edition depicts. Dates of construction, demolition and shoreline change require independent evidence.

## Expand or customize

1. Add a named location in `data/plates.json`. Specify a unique slug, observation notes, PDF page numbers (1-based), printed plate numbers, the 1884 crop and at least three well-spaced, noncollinear landmark pairs. Coordinates use an image scaled proportionally to 1,000 pixels wide, measured from its top left. Each row gives 1884 x/y followed by 1890 x/y.
2. To prepare new or revised crops, install `Pillow`, `PyMuPDF` and `numpy` in a separate virtual environment. Run `python scripts/prepare_plates.py /path/to/atlas-cache`. It downloads both original PDFs on first use, checks the edition hashes and writes WebP images only after the full set passes alignment checks. Review the maps visually before committing. For a different digital scan, review the edition and rights, hashes, page indices and control points again.
3. Run `node --test tests/*.test.mjs`, `python -m unittest discover -s tests`, and `python scripts/build.py`. Install the test dependency in `tests/browser-requirements.txt` and Chromium with `python -m playwright install chromium`, then run `python tests/browser_smoke.py`. Build and tests use the checked-in images offline.
4. Push the source and prepared map images to main. The Pages workflow publishes the verified static site. Its index, place pages and sitemap follow the manifest. These historical editions have no ongoing collection schedule.

## Privacy

Viewing and adjusting maps makes no external archive requests. Zoom and divider positions stay in the tab. Source and PDF links open the named public collections. The site uses CoolCode’s shared aggregate visit measurement.
