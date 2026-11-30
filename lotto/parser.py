"""Turn the PCSO results table into clean records."""
import re
from datetime import datetime

from bs4 import BeautifulSoup

# (game name, pattern, how many numbers, lowest, highest)
GAMES = [
    ("Ultra Lotto 6/58", r"6/58", 6, 1, 58),
    ("Grand Lotto 6/55", r"6/55", 6, 1, 55),
    ("Super Lotto 6/49", r"6/49", 6, 1, 49),
    ("Mega Lotto 6/45", r"6/45", 6, 1, 45),
    ("Lotto 6/42", r"6/42", 6, 1, 42),
    ("6D Lotto", r"\b6D\b|6-?Digit", 6, 0, 9),
    ("4D Lotto", r"\b4D\b|4-?Digit", 4, 0, 9),
    ("3D Lotto", r"\b3D\b|S[uw]ertres", 3, 0, 9),
    ("2D Lotto", r"\b2D\b|EZ2", 2, 1, 31),
]


def identify_game(raw):
    """Return (name, draw time, count, low, high), or None for other games."""
    for name, pattern, count, low, high in GAMES:
        if re.search(pattern, raw, re.I):
            time = re.search(r"(\d{1,2})(?::00)?\s*([AP]M)", raw, re.I)
            draw = f"{time[1]}{time[2].upper()}" if time else "9PM"
            return name, draw, count, low, high
    return None


def parse_row(cells):
    """Parse [game, combination, date, prize, winners]. None if not usable."""
    if len(cells) < 5:
        return None
    raw_game, combo, date, prize, winners = (c.strip() for c in cells[:5])
    game = identify_game(raw_game)
    if game is None:
        return None
    name, draw, count, low, high = game
    numbers = [int(n) for n in re.findall(r"\d+", combo)]
    # Skips placeholders and anything that cannot be a real result.
    if len(numbers) != count or not all(low <= n <= high for n in numbers):
        return None
    try:
        day = datetime.strptime(date, "%m/%d/%Y").date().isoformat()
        amount = float(re.sub(r"[^\d.]", "", prize) or 0)
        won = int(re.sub(r"\D", "", winners) or 0)
    except ValueError:
        return None
    width = 2 if high > 9 else 1
    return {
        "date": day,
        "game": name,
        "draw": draw,
        "combination": "-".join(f"{n:0{width}d}" for n in numbers),
        "prize": f"{amount:.2f}",
        "winners": str(won),
    }


def parse_html(html):
    """Return (records, rejected rows). Raises if the table is missing."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", id=re.compile(r"GridView1$"))
    if table is None:
        raise ValueError("Results table not found (page changed or request blocked)")
    records, rejected = [], []
    for tr in table.find_all("tr"):
        cells = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
        if len(cells) < 5:
            continue  # header or pager row
        record = parse_row(cells)
        if record:
            records.append(record)
        elif identify_game(cells[0]):
            rejected.append(cells)
    return records, rejected
