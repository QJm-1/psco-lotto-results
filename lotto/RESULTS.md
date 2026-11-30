# PCSO Lotto Results

Collects Philippine PCSO lotto results every day and keeps a history in this repository.

- Latest draw: [RESULTS.md](RESULTS.md) and `data/latest.json`
- Full collected history: `data/results.csv`
- Source: https://www.pcso.gov.ph/SearchLottoResult.aspx

## Games

| Game | Draw days | Time (PHT) |
|---|---|---|
| 2D (EZ2), 3D (Swertres) | Daily | 2PM, 5PM, 9PM |
| 4D | Mon, Wed, Fri | 9PM |
| 6D | Tue, Thu, Sat | 9PM |
| Lotto 6/42 | Tue, Thu, Sat | 9PM |
| Mega Lotto 6/45 | Mon, Wed, Fri | 9PM |
| Super Lotto 6/49 | Tue, Thu, Sun | 9PM |
| Grand Lotto 6/55 | Mon, Wed, Sat | 9PM |
| Ultra Lotto 6/58 | Tue, Fri, Sun | 9PM |

The program saves whatever PCSO publishes, so a schedule change needs no code change.

## Automatic updates

GitHub Actions runs at about 2:45, 5:45, 9:45 and 11:30 PM Philippine time.
Scheduled runs can start late. Each run rechecks the last 7 days, so missed results are filled in.

To run it by hand: **Actions → Update lotto results → Run workflow**.

## Run on your computer

    pip install -r requirements.txt
    python -m lotto                                   # last 7 days
    python -m lotto --from 2026-01-01 --to 2026-11-30  # older results

## If PCSO blocks the request

Websites sometimes refuse requests from cloud servers such as GitHub's.
If the workflow keeps failing:

1. Run `python -m lotto` on your own computer, then commit and push `data/` and `RESULTS.md`.
2. Or search on the PCSO page in your browser, save the page, and run
   `python -m lotto --html saved-page.html`.

## Tests

    pip install pytest
    python -m pytest

Tests use made-up sample pages and do not contact PCSO.

## Disclaimer

Unofficial project, not affiliated with PCSO. Verify winning numbers with PCSO.
Check the website's terms before heavy use, such as downloading many years at once.
