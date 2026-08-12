# KPI ratings portal structure

Source URL: https://settlement.kpi.ua/ratings  
Observed: 2026-08-12

## FACT

- The page title is “Рейтинг поселення”.
- It visibly provides separate filters “Обидві”, “Хвиля 1”, and “Хвиля 2”.
- The first-wave control showed 2,122 records; the second-wave control showed 0 at observation time.
- The page exposes a dormitory selector, name search, and columns for position, name, gender, unit, study format, three priorities, and status.
- A public JavaScript bundle is loaded from `/assets/index-DtbzTwiu.js` at the observed revision.

## UNKNOWN

- The portal's stable API endpoint, pagination contract, and persistent wave identifier are not documented in the public UI examined.
- Internal data model and server-side selection logic are unknown.

The parser is intentionally fail-closed: it requires an explicit first-wave marker and known table labels before it writes data.
