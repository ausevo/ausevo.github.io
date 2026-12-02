"""Work out which talks changed since the start of the conference day.

Used by programme_from_xlsx.py. A "baseline" snapshot of every talk is kept in
_data/schedule_baseline.yml and refreshed the first time the sync runs on each
conference day (Sydney time), using the programme as it was published the
night before. Anything that differs from that snapshot is a change.
"""
import html
import re

CONF_TAGS = re.compile(r"<[^>]+>")


def _plain(s):
    return re.sub(r"\s+", " ", html.unescape(CONF_TAGS.sub("", s or ""))).strip()


def snapshot(days):
    """Flatten a programme's days into {key: talk-info} (talks only)."""
    snap = {}
    for d in days:
        for it in d.get("items", []):
            for tr in it.get("tracks") or []:
                for x in tr.get("items", []):
                    if x.get("kind") != "talk":
                        continue
                    speaker, title = _plain(x.get("speaker")), _plain(x.get("title"))
                    key = (speaker + "|" + title).lower()
                    snap[key] = {
                        "speaker": speaker, "title": title,
                        "date": d["date"], "day": d.get("short", d["date"]),
                        "start": x.get("start"), "room": tr.get("room"),
                    }
            if it.get("type") == "plenary":
                speaker, title = _plain(it.get("speaker")), _plain(it.get("title"))
                snap[(speaker + "|" + title).lower()] = {
                    "speaker": speaker, "title": title, "date": d["date"],
                    "day": d.get("short", d["date"]), "start": it.get("start"),
                    "room": it.get("location"),
                }
    return snap


def diff(baseline, current):
    """List of change dicts: cancelled / added / moved."""
    changes = []
    for key, old in baseline.items():
        new = current.get(key)
        if new is None:
            changes.append({"type": "cancelled", **old})
        elif (old["date"], old["start"], old["room"]) != (new["date"], new["start"], new["room"]):
            changes.append({"type": "moved", **new,
                            "from": f'{old["day"]} {old["start"]}, {old["room"]}'})
    for key, new in current.items():
        if key not in baseline:
            changes.append({"type": "added", **new})
    order = {"cancelled": 0, "moved": 1, "added": 2}
    changes.sort(key=lambda c: (order[c["type"]], c["date"], c["start"] or ""))
    return changes
