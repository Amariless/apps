"""Counts the installer downloads of each app and writes one shields.io badge file per app.

Counted: the files a person downloads to install the app.
Not counted: update manifests, signatures, checksums, source code, and the
copies that only the built-in updaters fetch.
"""
import json
import os
import sys
import urllib.request

APPS = {
    "Sonora": "e8a33d",
    "Atelier": "d9822b",
    "Linux-Store": "7fbbb3",
    "Onyx": "6d5ce8",
    "Waypoint-Explorer": "1f8ad2",
    "Inkling": "4f7cff",
    "Emojify": "3b9eda",
    "Socialite": "6c5ce7",
    "atelier-mobile-releases": "d9822b",
}
INSTALLERS = (".exe", ".appimage", ".deb", ".rpm", ".pacman", ".flatpak", ".apk", ".zip", ".tar.gz")
SKIP = ("source", "explorador-gtk")


def releases(repo):
    page = 1
    while True:
        req = urllib.request.Request(
            f"https://api.github.com/repos/Amariless/{repo}/releases?per_page=100&page={page}",
            headers={"Accept": "application/vnd.github+json", "User-Agent": "apps-downloads"},
        )
        if os.environ.get("GH_TOKEN"):
            req.add_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
        with urllib.request.urlopen(req, timeout=30) as r:
            batch = json.load(r)
        yield from batch
        if len(batch) < 100:
            return
        page += 1


def count(repo, rels):
    total = 0
    for rel in rels:
        n = {a["name"]: a["download_count"] for a in rel["assets"]}
        for name, downloads in n.items():
            low = name.lower()
            if not low.endswith(INSTALLERS) or any(s in low for s in SKIP):
                continue
            # Waypoint's updater always fetches the signature too: those are updates.
            if repo == "Waypoint-Explorer":
                downloads = max(0, downloads - n.get(name + ".sig", 0))
            total += downloads
    return total


def short(n):
    return str(n) if n < 1000 else f"{n / 1000:.1f}".rstrip("0").rstrip(".") + "k"


def badge(n, color):
    return {"schemaVersion": 1, "label": "downloads", "message": short(n), "color": color}


def test():
    a = lambda name, n: {"name": name, "download_count": n}
    rel = [{"assets": [a("App.exe", 3), a("App.exe.sig", 50), a("latest.json", 900), a("App-x86_64", 40),
                       a("App-source.tar.gz", 7), a("App.AppImage", 5), a("App.AppImage.sig", 4), a("App.AppImage.zsync", 9)]}]
    assert count("Sonora", rel) == 8
    assert count("Waypoint-Explorer", rel) == 1
    assert [short(x) for x in (0, 999, 1000, 12340)] == ["0", "999", "1k", "12.3k"]


if __name__ == "__main__":
    test()
    out = sys.argv[1]
    total = 0
    for repo, color in APPS.items():
        n = count(repo, releases(repo))
        total += n
        with open(os.path.join(out, repo + ".json"), "w") as f:
            json.dump(badge(n, color), f)
        print(repo, n)
    with open(os.path.join(out, "all.json"), "w") as f:
        json.dump(badge(total, "3d444d"), f)
