# Chuckity.pro

A small game maker for our family: write code, press Run, get help one piece at a time, and add finished games to the family arcade.

This repository is separate from `recess-games` and does not touch it.

## What is here

| File | What it is |
|---|---|
| `index.html` | The whole page: editor, runner, helper chat, projects, arcade |
| `config.js` | Settings: the Firebase project, the helper's models, the daily helper limit |
| `fb.js` | The connection to Firebase (sign-in, saving, the helper) |
| `play.html` | An empty page games are shown in when the browser needs it |
| `firestore.rules` | Who may read and write. Pasted into the Firebase console, not read from here |

`index.html` is built from the Chuckity parts of the Family World page, so both stay the same program. Change Chuckity there and rebuild instead of editing `index.html` by hand.

## Publishing

The page is served by GitHub Pages from the `gh-pages` branch at https://mistysue-hub.github.io/chuckity/. Keep `main` and `gh-pages` the same: `git push origin main main:gh-pages`.

## Who can use it

Only Google accounts listed in the `allowed` collection of the Firestore database. To add someone: Firebase console → Firestore Database → `allowed` → Add document, with the document ID set to their email address in lower case. Add a boolean field `admin` set to `true` for a parent (a parent can see everyone's projects and remove any arcade game).

Without signing in, the page still works, but projects are kept in that browser only and the helper is off.

## Where things are kept (Firestore)

- `users/{uid}` – name; `users/{uid}/projects/{id}` – projects; `users/{uid}/days/{date}` – minutes, runs and helper questions for that day
- `assets/{id}` – pictures and sounds
- `arcade/{id}` – games added to the arcade
