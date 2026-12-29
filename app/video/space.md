# NASA and Wikimedia Commons

The space collection includes **508 NASA videos and five Wikimedia Commons files**. The 513 records occupy about 391 KB of JSON, or 41 KB compressed. Library links to item pages and stores no video, audio or thumbnails.

Try **Apollo 11** to compare NASA’s [Eagle Has Landed](https://images.nasa.gov/details/KSC-19690716-MH-NAS01-0001-The_Flight_of_Apollo_11_The_Eagle_Has_Landed_HS_from_Film_JSC-DVC_1928) with the [restored moonwalk recording](https://commons.wikimedia.org/wiki/File:Restored_Apollo_11_Moonwalk_-_Original_NASA_EVA_Mission_Video_-_Walking_on_the_Moon.webm) on Commons. The documentary and the three-hour recording cover the same mission. Each has its own entry.

## Sources and selection

Run `python3 video/space_import.py` from `app/` to rebuild `space.json` from four public metadata snapshots pinned to specific commits.

- Openfootage preserves a [NASA Perseverance search](https://github.com/o-avdieiev/openfootage/blob/db99aed035f80c12378604fd83b78dba756418c4/tests/fixtures/nasa/search_perseverance.json) and a [Commons Apollo 11 search](https://github.com/o-avdieiev/openfootage/blob/db99aed035f80c12378604fd83b78dba756418c4/tests/fixtures/commons/search_page.json).
- [NASA Media Explorer’s 1969 records](https://github.com/rmluck/NASA-Media-Explorer/blob/269cdbf8608c1cca7f97b19bea8b7b51b0cff64e/data/nasa_full_corpus/nasa_data_1969.json) supply mission footage. [Ephemeris candidates](https://github.com/crypticsaiyan/Ephemeris/blob/e90c7209c6b45e83f771542d3ad25a7ace887e60/data/candidates.json) expand coverage to astronomy, engineering and other science topics.

The importer keeps NASA video records with readable titles and skips many filename-like entries, B-roll and weekly updates. For each NASA ID or matching cleaned title, the first qualifying listing wins. This can hide distinct edits or miss alternate copies with different titles. Check footage, credits and running times before grouping across sources. Commons records use the file page ID and retain the description page, duration and short license label. Display titles, credits and languages for those five records are editorial.

NASA language is unknown, so an English filter excludes those listings. Most entries omit years because catalog dates may differ from filming, restoration or release dates. Selected years identify the event or work. NASA video types use title keywords with editorial overrides. Featured selections are editorial. The snapshots supply no comparable audience figures.

## Programmatic access and rights

- [NASA Image and Video Library search](https://images-api.nasa.gov/search?media_type=video&q=apollo&page_size=5) returns records under `collection.items[].data[0]`. Inspect `nasa_id`, `media_type`, `title`, `center`, `keywords` and `date_created`. Follow the collection’s next link for more results. Append the URL-encoded NASA ID to `https://images.nasa.gov/details/`. Check the [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/) and individual credits for third-party material, identifiable people and logo restrictions.
- [Commons search via the MediaWiki API](https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&origin=*&generator=search&gsrnamespace=6&gsrsearch=filetype%3Avideo%20Apollo%2011&prop=imageinfo&iiprop=url%7Csize%7Cextmetadata) targets the File namespace. Read `query.pages[].pageid` and `imageinfo[0]` for `descriptionurl`, available duration and `extmetadata` fields such as `Artist` and `LicenseShortName`. Pass the returned `continue` parameters into the next request. Verify attribution and reuse conditions on each file page.

The workspace returned HTTP 403 for direct provider requests. The API examples describe expansion paths. Live responses, request limits and playback were unverified. The portable updater does not poll these sources. Refreshing this selection requires reviewing new snapshots and rebuilding the catalog.
