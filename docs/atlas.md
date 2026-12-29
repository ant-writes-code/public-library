# World atlas

The atlas uses [Natural Earth](https://www.naturalearthdata.com/) public-domain country geometry (4.1.0) distributed in [world-atlas 2.0.2](https://github.com/topojson/world-atlas/tree/v2.0.2). We use the 1:110 million boundaries, projected with the Natural Earth I projection. Smaller places missing at that scale use dots at the projected centroid of the largest polygon in the 1:50 million file. Tuvalu uses a dot at Funafuti. The Oceania close-up wraps Pacific island markers across the date line.

The map is a small-scale browsing aid. Its boundaries reflect that release and can omit or simplify disputed areas and islands. Colors indicate browsing regions. Some places span multiple regions and appear under one heading for navigation. The text directory also includes historical names and other topics without an exact match in the map. Counts describe the local catalog. A blank region or zero count indicates no directly indexed works for that place in this snapshot.

## Regenerating the asset

The checked-in `app/src/world.json` is sufficient for normal offline builds. Maintainers can reproduce it with Node in a temporary directory. Run these commands from the `app/` folder.

```sh
out=$(mktemp -d)
cp ../docs/regenerate-atlas.mjs "$out/"
npm install --prefix "$out" --ignore-scripts world-atlas@2.0.2 d3-geo@3.1.1 topojson-client@3.1.0
node "$out/regenerate-atlas.mjs" discovery/places.json src/world.json
```

## world-atlas license

Copyright 2013-2019 Michael Bostock

Permission to use, copy, modify, and/or distribute this software for any purpose
with or without fee is hereby granted, provided that the above copyright notice
and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS
OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
