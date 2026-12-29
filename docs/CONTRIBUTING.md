# Contributing to Library

You can help someone discover a work without writing any code. A correction to a date, a confusing sentence in a guide or a search that misses an obvious result can all make good first contributions.

## Start with an idea

Search [existing issues](https://github.com/ant-writes-code/public-library/issues) for the work or topic. If someone has reported the same thing, a second example can help. Otherwise, choose a form.

| What you noticed | How to help |
| --- | --- |
| Two works would make an interesting pair | [Suggest a collection](https://github.com/ant-writes-code/public-library/issues/new?template=collection.yml). Give readers a question to explore and a place to start. |
| An edition, credit, chart value or explanation looks wrong | [Suggest a correction](https://github.com/ant-writes-code/public-library/issues/new?template=correction.yml). Point to the entry and share the best source you have. |
| Something breaks or a search misses a work | [Report a bug](https://github.com/ant-writes-code/public-library/issues/new?template=bug.yml). Give the steps, expected result and what happened. |

Issues, pull requests and attachments may be public. Use invented list names and sample searches. Crop out browser tabs, account information and file paths. Keep personal backups, local databases, keys and raw logs private. Read [Privacy](PRIVACY.md) for what Library stores.

For sensitive matters, follow the instructions for [copyright or credit concerns](ATTRIBUTION.md#sensitive-copyright-or-credit-concerns), [software vulnerabilities](SECURITY.md) or [community concerns](CODE_OF_CONDUCT.md#reporting-a-concern).

## Propose a collection

Imagine a reader opening the subject for the first time. Even a short pitch like this gives an editor enough to try the idea.

> **How can you tell the wind is there?** Look at John La Farge’s [*Peonies Blown in the Wind*](https://www.metmuseum.org/art/collection/search/5582). Which way do you think the air is moving? Now read the first chapter of George MacDonald’s [*At the Back of the North Wind*](https://www.gutenberg.org/ebooks/225). What changes when the wind can speak?

If you want to develop the idea, pick one work for someone with only five minutes. Point to a detail they can find. Introduce unfamiliar people and terms when they first appear. Give the reader a reason to move from each work to the next. Mix formats when they offer a different perspective. End with a comparison or question the reader can try for themselves.

### Editing a guide in the repository

1. Follow an existing guide in [curiosities.json](../app/enrich/collections/curiosities.json). The [collection files](../app/enrich/collections/) use `Discover` for playful or practical ideas and `Learn` for introductions to a topic. Keep published slugs stable so bookmarks still work.
2. To find a work ID, run the local server below and open `http://127.0.0.1:3000/api/books?q=Peonies+Blown`. You should find `met-5582` for La Farge’s work. Replace the search term and check the title and creator before copying the matching `id`. Use works in the bundled catalog.
3. Write at least two chapters. Give each an introduction and every work a note. Include a question or activity in a chapter’s `prompt`. Use each work once, choose one as the `pick` and select a `hero` with a bundled cover. A chart’s optional `focus` year must appear in the preview.
4. Choose a `query` that returns useful results. Link to at least two other guides in `next`. Link back from an existing guide and add the new slug to a relevant [subject area](../app/discovery/areas.json). For a new guide, update the expected totals in the [directory tests](../app/test_collections.py) and [browser tests](../app/portable/test_collections.py).
5. In the `app/` folder, run `python3 -m unittest test_collections test_categories`. Open the guide in Library and try **If you pick just one**. Does its note make sense on its own?

## Working from source

Use Python 3.10 or later with SQLite FTS5 and JSON support, Node.js 22.12 or later and npm. Open the `app/` folder in your terminal. Run these commands there to install dependencies and start the local server.

```sh
npm ci
npm run dev
```

Open the address printed by the server. The first run builds a local index. Stop with Ctrl+C and rerun `npm run dev` after edits. The [architecture guide](architecture.md) traces a query through both the local server and the portable file.

Run `npm test` for the Python and JavaScript tests, portable build and [search checks](../app/benchmark/README.md). For interface changes, install Playwright in a Python virtual environment and test the resulting `dist/Library.html`.

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
npm run test:browser
```

Try keyboard navigation, a narrow screen and offline use. For search changes, compare the same query in both editions and explain any changes to the leading results.

## Sending a pull request

Fork the repository, make a branch and keep the change focused. Explain who benefits and how you checked the result. Mention any checks you could not run. For a wording change, a before-and-after example may be enough.

Submit original code under the [MIT license](../LICENSE) and original documentation and editorial writing under [CC BY 4.0](LICENSE-CONTENT.md). For third-party material, include its source, creator, reuse terms and any edits. Check the [source credits](ATTRIBUTION.md) and link to the provider if redistribution rights are unclear.

Leave local builds, optional enrichment and personal files out of commits. Maintainers update the shared `Library.html` snapshot using the [release guide](releasing.md).
