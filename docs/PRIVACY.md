# Privacy in Library

The downloaded Library.html can open, search, display bundled previews and organize a shelf offline. Library has no account service, advertising, analytics, tracking pixels or crash reporting. The program runs only while you have it open.

## What stays in your browser

Bookmarks, list names and collection progress use local browser storage. Search terms and filters can appear in the address bar and browser history. To support Back and Forward, browser history can also store the ID of an open work and its chart position. Your browser, extensions, device backups or browser sync may record activity independently. Shared browser profiles share storage.

Keep the HTML in the same place and use the same browser profile. File storage rules vary by browser. Moving the file, clearing site data or ending a private session can make saves unavailable. Use **Saved → Backup & restore** to export before moving or upgrading. Treat the JSON as private. It contains unencrypted identifiers, list names and progress that can reveal your interests. Restore works locally and replaces current personal data after confirmation.

To remove local data, clear storage for this file or site in your browser. Remove any downloaded backups separately. Library has no server copy to recover.

## When a connection is used

| Choice | Request and recipient |
| --- | --- |
| Open the downloaded file, search, explore charts or save a work | Library uses the catalog inside the file. These actions make no network requests with online art images off. |
| Enable online art images | Your browser requests available images as you browse. Museum servers see the requested image and your network address. Reload to switch this off. |
| Open a provider or project link | Your browser visits the destination, which has its own privacy practices and may use cookies. |
| Use the optional server | Queries and requested IDs go to your local Python process. It disables request logging and binds to the loopback address by default. Keep it local. |
| Visit the project website or choose **Open Library** | The hosting provider receives the web requests to load the pages. Search runs on your device. The web version uses browser storage separate from the downloaded file. |

The catalog is a fixed snapshot. Library never contacts a server to check for new listings. To get newer listings, download **Library.html** from a future release.

Please leave personal backups, paths, account details and identifying screenshots out of public issues. Use the separate instructions for [sensitive copyright or credit concerns](ATTRIBUTION.md#sensitive-copyright-or-credit-concerns) and [software vulnerabilities](SECURITY.md).
