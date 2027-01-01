"""Collects unique item prices for Remnant Toolkit, once an hour.

poe.ninja asks tools to fetch from one place instead of from every user's
computer (https://poe.ninja/docs/api). This script is that one place: the app
only reads the file it writes.
"""
import json, sys, time, urllib.parse, urllib.request

BASE = "https://poe.ninja/poe2/api/economy"
AGENT = "RemnantToolkit-prices/1.0 (+https://github.com/iWouterM/remnant-toolkit)"
TYPES = ["UniqueWeapons", "UniqueArmours", "UniqueAccessories", "UniqueFlasks",
         "UniqueCharms", "UniqueJewels", "UniqueSanctumRelics", "UniqueTablets"]
LEAGUES = 4


def get(path):
    request = urllib.request.Request(BASE + path, headers={"User-Agent": AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def clean(text):
    return " ".join(str(text or "").split())


def rows(league):
    best = {}
    for kind in TYPES:
        try:
            data = get("/stash/current/item/overview?league=%s&type=%s" % (urllib.parse.quote(league), kind))
        except Exception as problem:
            print("skipped", league, kind, problem)
            continue
        core = data.get("core") or {}
        rate = 1.0 if core.get("primary") == "divine" else (core.get("rates") or {}).get("divine", 0)
        for line in data.get("lines") or []:
            price = (line.get("primaryValue") or 0) * rate
            name, base, count = clean(line.get("name")), clean(line.get("baseType")), int(line.get("listingCount") or 0)
            if not name or price <= 0:
                continue
            key = (name, base)
            if key in best and best[key][1] >= count:
                continue
            week = [x for x in (line.get("sparkLine") or {}).get("data") or [] if x is not None]
            best[key] = (price, count, ",".join("%g" % round(x, 2) for x in week))
        time.sleep(1)
    return ["%s\t%s\t%.5g\t%d\t%s" % (n, b, p, c, w) for (n, b), (p, c, w) in sorted(best.items())]


def main(target):
    out, total = ["v1\t%d" % time.time()], 0
    for league in get("/leagues")[:LEAGUES]:
        found = rows(league["id"])
        if found:
            out.append("L\t" + clean(league["id"]))
            out += found
            total += len(found)
    print("prices:", total)
    if total < 100:
        sys.exit("Too few prices, keeping the old file.")
    with open(target, "w", encoding="utf-8", newline="\n") as file:
        file.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
