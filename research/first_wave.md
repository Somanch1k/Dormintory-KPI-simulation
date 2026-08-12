# First wave

## FACT

The ratings UI observed on 2026-08-12 had a distinct button labelled `Хвиля 1 2122`; this is the selected source scope for this project. “Обидві” must not be used as the simulation source because it combines waves.

## Data loading

Use `python main.py scrape --input <saved-first-wave-page.html>`. Save the page only after selecting the `Хвиля 1` control. The scraper checks the marker and stops if it cannot verify it. It writes local-only source HTML, parsed JSON, metadata and an anonymised normalized dataset.

## UNKNOWN

The page did not expose a documented stable numerical wave ID. It is therefore retained as a human-verifiable UI label rather than guessed.
