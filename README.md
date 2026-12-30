# Kindle Daily Quote

One quote a day on an old Kindle, served from a home NAS. The NAS builds each page and the Kindle's Experimental Browser only displays it, so there is no JavaScript and nothing to install on the Kindle.

Small donations are welcome and help me maintain the app: [ko-fi.com/ivomihaylov](https://ko-fi.com/ivomihaylov)

![A quote page at Kindle screen size](docs/quote-page.png)

## What it does

- Shows the same quote all day, chosen by the server's clock (Europe/London by default).
- Shows every enabled quote once before any repeats.
- **Another quote** gives a random one. **Today** goes back.
- Reloads itself every hour, which is easy to switch off.
- Keeps all quotes in one file you can edit by hand, `quotes.json`.
- Black serif text on white, plain HTML and CSS 2.1, and each quote fits one screen.

## Two versions

Both show the same page and read the same kind of `quotes.json`. Pick one.

| | Built-in web server (PHP) | Docker (Python) |
|---|---|---|
| Folder | `builtin-webserver/quotes/` | everything else |
| Address | `http://your-nas/quotes/` | `http://your-nas:8085/` |
| Random quote | `/quotes/?random=1` | `/random` |
| After you add or hide a quote | The order reshuffles, so today's quote can change | Today's quote stays, unless you hide it |
| If the file has a typing mistake | Shows an error until fixed | Keeps the last good version until restarted |

**Try the built-in version first.** It uses the normal web port. One developer found that an old Paperwhite [could not open a page on port 8787, while port 80 worked](https://github.com/codecube/kindle-mcp-dashboard/blob/main/docs/EY21-5.6.1.1.md).

### Built-in web server

Needs a web server with PHP 7 or later, such as the one included with QNAP.

1. Copy the `quotes` folder from `builtin-webserver` into the NAS's `Web` shared folder.
2. Open `http://your-nas/quotes/` on a computer. You should see today's quote.
3. Open the same address on the Kindle and bookmark it.

If you see "Forbidden", give `everyone` Read Only access to the `Web` shared folder.

### Docker on QNAP Container Station

1. Copy this whole folder to the NAS as `/share/Container/kindle-quotes`.
2. In Container Station, open **Applications**, then **Create**.
3. Name it `kindle-quotes` and paste in `docker-compose.yml`.
4. Press **Validate**, then **Create**. The first build needs internet access.
5. Open `http://your-nas:8085/`.

Or over SSH:

```
cd /share/Container/kindle-quotes
docker compose up -d --build
```

### Without a NAS

Needs Python 3.9 or later. On Windows, first run `pip install tzdata`.

```
DATA_DIR=./data python3 app/app.py
```

Then open `http://localhost:8085/`.

## Editing the quotes

The Docker version reads `data/quotes.json`. The built-in version reads `builtin-webserver/quotes/quotes.json`. They start out identical; edit the one you use.

```json
{
  "id": "my-quote-01",
  "quote": "Your quote here.",
  "book_title": "Book Title",
  "author": "Author Name",
  "category": "personal_development",
  "source_format": "txt",
  "enabled": true
}
```

- Give every quote a different `id`, and put a comma between blocks.
- To hide a quote, change `true` to `false`.
- Write a quote mark inside the text as `\"`.
- No restart is needed. Reload the page.

## Settings

| Setting | Built-in version, top of `index.php` | Docker version, `docker-compose.yml` |
|---|---|---|
| Auto-reload, in seconds (0 is off) | `$REFRESH_SECONDS` | `REFRESH_SECONDS` |
| Time zone | `$TIMEZONE` | `TZ` |

## What has been tested

- Every quote fits a 758 x 800 screen without scrolling, in desktop Chrome.
- The daily quote stays put on reload, and all quotes show before any repeats.
- Not yet tested: the Docker build, and a real Kindle.

## Privacy

The app sends nothing anywhere and has no tracking. It also has no password, so keep it on your home network. See [PRIVACY.md](PRIVACY.md).

## Layout

- `builtin-webserver/quotes/` the PHP version and its quotes
- `app/app.py` the Python version, standard library only
- `data/quotes.json` the quotes for the Python version
- `Dockerfile`, `docker-compose.yml`, `requirements.txt` the Docker files
- `docs/BOOKS.md` the books the quotes come from

## Licence

[MIT](LICENSE) for the code only. The quotes belong to their authors and publishers, are not covered by that licence, and each one names its book and author. [docs/BOOKS.md](docs/BOOKS.md) lists them all.
