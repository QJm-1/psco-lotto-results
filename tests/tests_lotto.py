"""All numbers below are made up for testing."""
from datetime import date

import pytest

from lotto import fetcher, parser, storage
from lotto.__main__ import main


def page(*rows):
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return (
        '<table id="cphContainer_cpContent_GridView1">'
        f"<tr><th>LOTTO GAME</th></tr>{body}</table>"
    )


ULTRA = ["Ultra Lotto 6/58", "01-02-03-04-05-58", "11/29/2026", "50,000,000.00", "0"]
EZ2 = ["EZ2 Lotto 2PM", "31-07", "11/29/2026", "4,000.00", "120"]
D3 = ["Suertres Lotto 9PM", "0-0-7", "11/30/2026", "4,500.00", "33"]


@pytest.mark.parametrize("raw,name", [
    ("Ultra Lotto 6/58", "Ultra Lotto 6/58"),
    ("Grand Lotto 6/55", "Grand Lotto 6/55"),
    ("Superlotto 6/49", "Super Lotto 6/49"),
    ("Megalotto 6/45", "Mega Lotto 6/45"),
    ("Lotto 6/42", "Lotto 6/42"),
    ("6D Lotto", "6D Lotto"),
    ("4Digit", "4D Lotto"),
    ("3D Lotto 5PM", "3D Lotto"),
    ("2D Lotto 9PM", "2D Lotto"),
])
def test_game_names(raw, name):
    assert parser.identify_game(raw)[0] == name


def test_parse():
    records, rejected = parser.parse_html(page(ULTRA, EZ2, D3))
    assert not rejected
    assert records[0]["prize"] == "50000000.00"
    assert records[1] == {
        "date": "2026-11-29", "game": "2D Lotto", "draw": "2PM",
        "combination": "31-07", "prize": "4000.00", "winners": "120",
    }
    assert records[2]["combination"] == "0-0-7"


@pytest.mark.parametrize("combo", ["", "TBA", "01-02-03", "01-02-03-04-05-59"])
def test_bad_combination_rejected(combo):
    records, rejected = parser.parse_html(page([ULTRA[0], combo, *ULTRA[2:]]))
    assert records == [] and len(rejected) == 1


def test_missing_table():
    with pytest.raises(ValueError):
        parser.parse_html("<html>Access denied</html>")


def test_form():
    def select(name, *values):
        options = "".join(f'<option value="{v}">{v}</option>' for v in values)
        return f'<select name="x${name}">{options}</select>'

    html = (
        '<input type="hidden" name="__VIEWSTATE" value="abc">'
        + select("ddlStartMonth", "November", "December")
        + select("ddlStartDate", "24") + select("ddlStartYear", "2026")
        + select("ddlEndMonth", "December") + select("ddlEndDay", "1")
        + select("ddlEndYear", "2026")
        + '<select name="x$ddlSelectGame"><option value="0">All Games</option></select>'
        + '<input type="submit" name="x$btnSearch" value="Search Lotto">'
    )
    form = fetcher.build_form(html, date(2026, 11, 24), date(2026, 12, 1))
    assert form["__VIEWSTATE"] == "abc"
    assert form["x$ddlStartMonth"] == "November"
    assert form["x$ddlEndDay"] == "1"
    assert form["x$ddlSelectGame"] == "0"
    assert form["x$btnSearch"] == "Search Lotto"


def test_import_is_repeatable(tmp_path, capsys):
    source = tmp_path / "saved.html"
    source.write_text(page(ULTRA, EZ2, D3))
    args = ["--html", str(source), "--out", str(tmp_path)]
    assert main(args) == 0
    first = (tmp_path / "data/results.csv").read_text()
    assert main(args) == 0
    assert (tmp_path / "data/results.csv").read_text() == first
    assert "0 new or updated draws; 3 stored" in capsys.readouterr().out
    assert "2026-11-30" in (tmp_path / "RESULTS.md").read_text()


def test_correction_replaces_old_value():
    old, _ = parser.parse_html(page(EZ2))
    new = [dict(old[0], winners="121")]
    merged, changed = storage.merge(old, new)
    assert merged == new and changed == 1


def test_failure_changes_nothing(tmp_path):
    source = tmp_path / "blocked.html"
    source.write_text(page())
    assert main(["--html", str(source), "--out", str(tmp_path)]) == 1
    assert not (tmp_path / "data").exists()
