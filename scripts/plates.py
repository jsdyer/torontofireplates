"""Render the comparison desk, index and source notes as crawlable HTML."""
from html import escape
from urllib.parse import quote


def attr(value):
    return escape(str(value), quote=True)


def place_href(prefix, place):
    return prefix + 'results/' + place['slug'] + '/'


def map_url(prefix, place, edition):
    return prefix + 'maps/' + place['slug'] + '-' + edition + '.webp'


def edition_link(entry, year):
    commons = 'https://commons.wikimedia.org/wiki/File:' + quote(entry['file'], safe='_,')
    return (f'<li><strong>{year}</strong> <a href="{attr(entry["catalogue"])}">{attr(entry["title"])}</a>. '
            f'Chas. E. Goad. Library and Archives Canada, {attr(entry["record"])}. '
            f'<a href="{attr(commons)}">Public-domain scan and reuse details</a>.</li>')


def sources(editions):
    records = ''.join(edition_link(entry, year) for year, entry in editions.items())
    return (f'<section class="sources" id="sources"><h2>Sources and alignment</h2><p>The original Goad '
            'atlases were drawn for insurance and property reference. Each comparison uses a cropped scan '
            'from each edition, matched at several shared features. Some lines still drift. A building first '
            'shown in 1890 may have existed before the map was updated.</p><ul>' + records +
            '</ul><p>The browser loads the map images from CoolCode. Opening an archive link takes you to its publisher.</p></section>')


def directory(index, prefix):
    cards = []
    for place in index['places']:
        cards.append(f'<a class="record" href="{attr(place_href(prefix,place))}">'
                     f'<img loading="lazy" src="{attr(map_url(prefix,place,"1890"))}" alt="">'
                     f'<h2>{attr(place["title"])}</h2><p>{attr(place["description"])}</p></a>')
    return '<section class="records" aria-label="Mapped places">' + ''.join(cards) + '</section>' + sources(index['editions'])


def comparison(index, place, prefix):
    nav = []
    for record in index['places']:
        current = ' aria-current="page"' if record['slug'] == place['slug'] else ''
        nav.append(f'<a{current} href="{attr(place_href(prefix,record))}">{attr(record["short"])}</a>')
    place_nav = '<nav class="places" aria-label="Choose a place">' + ''.join(nav) + '</nav>'
    images = []
    links = []
    full = []
    for (year, edition), page, plate in zip(index['editions'].items(), place['pages'], place['plates']):
        url = map_url(prefix, place, year)
        images.append(f'<div class="layer year-{year}"><img alt="{attr(place["title"])} on the {year} '
                      f'Goad atlas, plate {plate}" src="{attr(url)}" draggable="false"></div>')
        links.append(f'<a href="{attr(url)}">Open {year} crop</a>')
        full.append(f'<a href="{attr(edition["pdf"])}#page={page}">{year} · plate {plate}</a>')
    notes = ''.join(f'<h3>{attr(title)}</h3><p>{attr(text)}</p>' for title, text in place['notes'])
    box = place['crop']
    ratio = f'{box[2]-box[0]} / {box[3]-box[1]}'
    extra = ''
    if detail := place.get('detail'):
        url = map_url(prefix, place, 'detail')
        pdf = index['editions'][detail['year']]['pdf']
        extra = (f'<section class="detail"><div><h2>Davisville at street scale</h2>'
                 f'<p>{attr(detail["caption"])}</p><p><a href="{attr(pdf)}#page={detail["page"]}">Full 1890 plate 38</a>'
                 f' · <a href="{attr(detail["report"])}">City heritage report, page 13</a></p></div>'
                 f'<a href="{attr(url)}"><img src="{attr(url)}" loading="lazy" alt="1890 detail showing the Davisville '
                 'lots and buildings beside Yonge Street"></a></section>')
    return place_nav + f"""
      <section class="workspace" aria-label="Compare atlas editions">
        <div class="map-column">
          <div class="plate-heading"><div><h2>{attr(place['title'])}</h2><p>{attr(place['caption'])}</p></div></div>
          <figure>
            <div class="board" id="map" style="--map-ratio:{ratio}">
              {''.join(images)}
              <span class="year-label early" aria-hidden="true">1884</span><span class="year-label late" aria-hidden="true">1890</span>
              <span class="seam" aria-hidden="true"><span>‹ ›</span></span>
              <input type="range" class="scrubber" id="reveal" min="0" max="100" value="50" aria-label="Width of 1884 map" aria-valuetext="50% 1884, 50% 1890" hidden>
            </div>
            <figcaption>Drag the divider across the plate. With a keyboard, use the arrow keys on the divider.</figcaption>
          </figure>
          <div class="controls" id="controls" hidden>
            <div class="modes" role="group" aria-label="Edition view">
              <button data-split="100">1884 only</button><button data-split="50" aria-pressed="true">Split</button><button data-split="0">1890 only</button>
            </div>
            <label>Zoom <select id="zoom" aria-label="Zoom"><option value="1">1×</option><option value="1.6">1.6×</option><option value="2.5">2.5×</option></select></label>
            <label id="position-field" hidden>Area <select id="position" aria-label="Area"><option value="50,50">Centre</option><option value="0,0">Upper left</option><option value="50,0">Upper centre</option><option value="100,0">Upper right</option><option value="0,50">Left</option><option value="100,50">Right</option><option value="0,100">Lower left</option><option value="50,100">Lower centre</option><option value="100,100">Lower right</option></select></label>
          </div>
          <noscript><p>Open each edition below to compare the full images.</p></noscript>
          <p class="image-links">{' · '.join(links)}</p>
        </div>
        <aside class="notes"><h2>On this plate</h2>{notes}<div class="full-plates"><h3>Original atlas pages</h3>{' '.join(full)}<small>Complete atlas PDFs · 43 and 55 MB</small></div></aside>
      </section>
      {extra}
      <section class="alignment"><h2>How these sheets line up</h2><p>{attr(place['alignment'])} These fixed reference points set the position, rotation and scale of the 1890 crop.</p></section>
      """ + sources(index['editions'])
