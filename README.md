# Library

I’ve always been fascinated by how much free knowledge is out there on sites like [Project Gutenberg](https://www.gutenberg.org/) and [LibriVox](https://librivox.org/). But I find that many sites like those are often thin slices of information (e.g., just ebooks) and have UI/UX that's hard to navigate. Hence, this project!

This is my attempt at bringing together dispersed, free knowledge sources into one "public library" that makes it easy to search for works on topics you're interested in and even easier to discover works you may be interested in but have never heard of before. **114,797 works. 40 curated collections. 416 interactive charts. One HTML file.**

## How to access it

**In your browser**, visit the [Library website](https://ant-writes-code.github.io/public-library/) and choose **Open Library**. The catalog fits your phone, tablet or computer. You need an internet connection to open it, but there’s no file to save or app to install.

**For offline use on a computer**, [open Library.html on GitHub](https://github.com/ant-writes-code/public-library/blob/main/Library.html) and click the **↓ Download raw file** button in the upper right. That’s the only file you need (about 17 MB). You can download it even if GitHub says it’s too large to preview.

## Get started

1. Choose **Open Library** on the website or double-click your downloaded **Library.html** file.
2. Search for a topic or open **Collections** to browse.
3. When you’re online, follow a work’s link to read, listen, watch or download it from the original website.

![Library’s home screen with a search box, format choices and illustrated book covers](docs/library.jpg)

## Two ways to explore

- **Look for something specific.** Search specific works, authors, artists, or topics. These can range from a time period to a historical event to a philosophical movement and more.
- **Discover something new.** Open **Collections** to find curated collections of works around specific events, notable movements, or just fun pairings like Adventures At Sea.

**Library.html** is a snapshot of works available in our source set at the time of the latest release. Future releases will include newer listings. Your browser stores your bookmarks and lists, so use **Saved → Backup & restore** before moving or replacing the file. The [user guide](docs/user-guide.md) walks you through the steps.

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

Install [Node.js](https://nodejs.org/) 24 LTS and [Python](https://www.python.org/downloads/) 3.10 or newer. Make sure `python3` runs Python in your terminal.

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
