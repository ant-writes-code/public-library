# Library

I’ve always been fascinated by how much free knowledge is out there on sites like [Project Gutenberg](https://www.gutenberg.org/) and [LibriVox](https://librivox.org/). But I find that many sites like those are often thin slices of information (e.g., just ebooks) and have UI/UX that's hard to navigate. Hence, this project!

This is my attempt at bringing together dispersed, free knowledge sources into one "public library" that makes it easy to search for works on topics you're interested in and even easier to discover works you may be interested in but have never heard of before. **114,797 works. 40 curated collections. 416 interactive charts. One HTML file.**

## How to access it

**[Open Library.html on GitHub](https://github.com/ant-writes-code/public-library/blob/main/Library.html)** and click the **↓ Download raw file** button in the upper right. That’s the only file you need (about 24 MB). You can download it even if GitHub says it’s too large to preview.

## Get started

1. Double-click **Library.html** in your Downloads folder to open it in your browser. There’s nothing to install.
2. Search for a topic or open **Collections** to browse. The entire catalog works offline.
3. When you’re online, follow a work’s link to read, listen, watch or download it from the original website.

![Library’s home screen with a search box, format choices and illustrated book covers](docs/library.jpg)

## Two ways to explore

- **Follow a question.** Search **Great Depression**. Compare countries in the chart *Who recovered first? GDP per person*. Then watch a documentary about the Dust Bowl. What did the chart leave out?
- **Find a surprise.** Open **Collections → The Moon before we got there**. How did moviegoers see a lunar landing in 1902? Start with Jules Verne’s giant cannon, then see how filmmaker Georges Méliès imagined the trip.

Curious about the real space race? Choose **Datasets** and move the slider on *The space race, year by year* to 1969. The charts work offline. **More datasets** links to additional tables online.

**Library.html** is a snapshot. Future releases will include newer listings. Your browser stores your bookmarks and lists, so use **Saved → Backup & restore** before moving or replacing the file. The [user guide](docs/user-guide.md) walks you through the steps.

## Help improve Library

You don’t need to be a programmer to contribute.

- [Suggest a collection](https://github.com/ant-writes-code/public-library/issues/new?template=collection.yml)
- [Report a factual error or broken link](https://github.com/ant-writes-code/public-library/issues/new?template=correction.yml)
- [Report a bug or disappointing search result](https://github.com/ant-writes-code/public-library/issues/new?template=bug.yml)

Treat these reports as public. For [sensitive copyright or credit concerns](docs/ATTRIBUTION.md#sensitive-copyright-or-credit-concerns) or [security vulnerabilities](docs/SECURITY.md), follow the separate reporting instructions.

## Make your own version

Cloning gives you a copy of the whole project. You can experiment without changing the original.

**On Windows or Mac**

1. Install [GitHub Desktop](https://desktop.github.com/).
2. At the top of this page, click the green **Code** button and select **Open with GitHub Desktop**.
3. Choose where to save the project, then click **Clone**. Use **Show in Explorer** or **Show in Finder** to open the folder.

**With Git in a terminal**

```sh
git clone https://github.com/ant-writes-code/public-library.git
```

<details>
<summary>Try an edit and build your own HTML file</summary>

Install [Node.js](https://nodejs.org/) 22.12 or newer and [Python](https://www.python.org/downloads/) 3.10 or newer. Make sure `python3` runs Python in your terminal.

For a first experiment, open [shelves.json](app/enrich/collections/shelves.json) in a text editor. Find “Book a seat in a cannonball” and change the chapter title, keeping the quotation marks. Save the file.

Open a terminal in the cloned **public-library** folder and run these commands, one per line.

```sh
cd app
npm ci
npm run portable
```

Double-click **app/dist/Library.html** and open the Moon collection to see your change. The original **Library.html** stays intact. For later edits, run `npm run portable` again from the **app** folder.

[How search works](docs/architecture.md) · [Test and release](docs/releasing.md)

</details>

[Contributing](docs/CONTRIBUTING.md) · [Sources and credits](docs/ATTRIBUTION.md) · [Privacy](docs/PRIVACY.md) · [Security](docs/SECURITY.md) · [What changed](docs/CHANGELOG.md)

Original code uses [MIT](LICENSE) and original writing uses [CC BY 4.0](docs/LICENSE-CONTENT.md). See the [illustration permissions](docs/LICENSE-CONTENT.md#generated-illustrations) for forks and modified builds. Third-party works, images, data and [software](docs/THIRD_PARTY_NOTICES.txt) have their own terms.
