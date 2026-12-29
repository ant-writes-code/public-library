# Privacy in Library

The downloaded Library.html can open, search, display bundled previews and organize a shelf offline. Library has no account service, advertising, analytics, tracking pixels or crash reporting. The program runs only while you have it open.

## What stays in your browser

Bookmarks, list names, collection progress, update preferences and cached additions use local browser storage. Search terms and filters can appear in the address bar and browser history. Your browser, extensions, device backups or browser sync may record activity independently. Shared browser profiles share storage.

Keep the HTML in the same place and use the same browser profile. File storage rules vary by browser. Moving the file, clearing site data or ending a private session can make saves unavailable. Use **Saved → Backup & restore** to export before moving or upgrading. Treat the JSON as private. It contains unencrypted identifiers, list names and progress that can reveal your interests. Restore works locally and replaces current personal data after confirmation. It does not import update preferences or cached works.

To remove local data, clear storage for this file or site in your browser. This also removes the update cache and preferences. Remove any downloaded backups separately. Library has no server copy to recover.

## When a connection is used

| Choice | Request and recipient |
| --- | --- |
| Keep offline, or leave the question unanswered | The portable app makes no automatic checks. Existing explicit weekly preferences are respected. |
| Check weekly or Check now | GitHub hosts public metadata at api.github.com and raw.githubusercontent.com. Requests include ordinary network information such as your IP address and the catalog or chunk requested. Checks send no search terms, bookmarks or reading history. The four feeds total roughly 36 MB before compression, plus any needed LibriVox details. |
| Enable online art images | Your browser requests available images as you browse. Museum servers see the requested image and your network address. Reload to switch this off. |
| Open a provider or project link | Your browser visits the destination, which has its own privacy practices and may use cookies. |
| Use the optional server | Queries and requested IDs go to your local Python process. It disables request logging and binds to the loopback address by default. Keep it local. |
| Visit a hosted project page or demo | The hosting provider receives the initial web request. A hosted demo has its own browser storage, separate from your downloaded file. |

**Catalog information** lets you change the weekly preference. Pausing future checks leaves downloaded listings in place. An in-progress request may finish. Checks add metadata only. Download a new copy of Library.html for changes to the software, collections and bundled snapshots.

Please leave personal backups, paths, account details and identifying screenshots out of issues. Use the [security reporting guide](SECURITY.md) for sensitive reports.
