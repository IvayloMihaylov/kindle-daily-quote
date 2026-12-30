# Privacy

Daily Quote runs on your own NAS or computer. The developer runs no server for it and receives nothing: no accounts, analytics, adverts, cookies or tracking.

## What is kept, and where

| What | Where |
|---|---|
| Your quotes | `quotes.json` on your NAS |
| Which quotes have been shown (Docker version only) | `data/daily-state.json` on your NAS |

The app itself writes no visitor log. Your NAS's own web server may keep one, depending on its settings.

## What is sent

Nothing. While running, the app contacts no other service, and its pages load no fonts, scripts or pictures from elsewhere. Building the Docker version downloads Python from Docker Hub and one small time-zone package from PyPI.

## Who can read it

There is no password. Any device that can reach the page can read the quotes. Keep it on your home network and do not forward its port on your router.

## Deleting your data

- Built-in web server version: delete the `quotes` folder from the web share.
- Docker version: remove the container, then delete its folder.
