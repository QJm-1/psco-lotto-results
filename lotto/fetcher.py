"""Download search results from the official PCSO page (an ASP.NET form)."""
import calendar
import time

import requests
from bs4 import BeautifulSoup

URL = "https://www.pcso.gov.ph/SearchLottoResult.aspx"
HEADERS = {"User-Agent": "pcso-lotto-results/1.0 (personal results archive)"}


def _pick(select, wanted):
    """Return the value of the first <option> matching any wanted string."""
    wanted = [w.lower() for w in wanted]
    for option in select.find_all("option"):
        text = option.get_text(strip=True)
        value = option.get("value", text)
        if value.lower() in wanted or text.lower() in wanted:
            return value
    raise ValueError(f"No option {wanted} in {select.get('name')}")


def build_form(html, start, end):
    """Fill in the search form found in html for the date range."""
    soup = BeautifulSoup(html, "html.parser")
    form = {
        i["name"]: i.get("value", "")
        for i in soup.find_all("input", type="hidden")
        if i.get("name")
    }
    filled = set()
    for select in soup.find_all("select"):
        name = select.get("name", "")
        for prefix, day in (("Start", start), ("End", end)):
            if f"ddl{prefix}Month" in name:
                month = calendar.month_name[day.month]
                form[name] = _pick(select, [month, str(day.month)])
                filled.add(prefix + "M")
            elif f"ddl{prefix}Da" in name:  # ddlStartDate / ddlEndDay
                form[name] = _pick(select, [str(day.day), f"{day.day:02d}"])
                filled.add(prefix + "D")
            elif f"ddl{prefix}Year" in name:
                form[name] = _pick(select, [str(day.year)])
                filled.add(prefix + "Y")
        if "ddlSelectGame" in name:
            options = select.find_all("option")
            every = [o for o in options if "all" in o.get_text().lower()]
            chosen = (every or options)[0]
            form[name] = chosen.get("value", chosen.get_text(strip=True))
    button = soup.find("input", attrs={"name": lambda n: n and n.endswith("btnSearch")})
    if len(filled) != 6 or button is None:
        raise ValueError("Search form not found (page changed or request blocked)")
    form[button["name"]] = button.get("value", "Search Lotto")
    return form


def fetch_html(start, end, attempts=3, wait=30):
    """Return the results page for start..end, retrying temporary failures."""
    for attempt in range(1, attempts + 1):
        try:
            with requests.Session() as session:
                session.headers.update(HEADERS)
                first = session.get(URL, timeout=60)
                first.raise_for_status()
                form = build_form(first.text, start, end)
                result = session.post(URL, data=form, timeout=60)
                result.raise_for_status()
                return result.text
        except (requests.RequestException, ValueError) as error:
            if attempt == attempts:
                raise
            print(f"Attempt {attempt} failed: {error}. Retrying in {wait}s.")
            time.sleep(wait)
