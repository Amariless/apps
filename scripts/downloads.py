"""Counts the installer downloads of each app and writes one shields.io badge file per app.

Counted: the files a person downloads to install the app.
Not counted: update manifests, signatures, checksums, source code, the copies
that only the built-in updaters fetch, and bots that download whole releases.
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
    "Kalky": "1f6f5c",
    "Dial-Settings": "0d6b5a",
    "atelier-mobile-releases": "d9822b",
}
INSTALLERS = (".exe", ".appimage", ".deb", ".rpm", ".pacman", ".flatpak", ".apk", ".zip", ".tar.gz", ".pkg.tar.zst")
HELPERS = (".sig", ".sha256", ".zsync", ".blockmap")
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


def count(rels):
    total = 0
    for rel in rels:
        n = {a["name"]: a["download_count"] for a in rel["assets"]}
        # Bots fetch every file of a new release, checksums and signatures included. Hardly any person
        # downloads those, so their count says how many bots (and signed updates) to take away.
        lists = [c for name, c in n.items() if name.lower().startswith("sha256sums")]
        helpers = [c for name, c in n.items() if name.lower().endswith(HELPERS)]
        bots = max(lists) if lists else min(helpers, default=0)
        for name, downloads in n.items():
            low = name.lower()
            if not low.endswith(INSTALLERS) or any(s in low for s in SKIP):
                continue
            own = max(n.get(name + h, 0) for h in HELPERS)
            total += max(0, downloads - max(bots, own))
    return total


def short(n):
    return str(n) if n < 1000 else f"{n / 1000:.1f}".rstrip("0").rstrip(".") + "k"


def badge(n, color):
    return {"schemaVersion": 1, "label": "downloads", "message": short(n), "color": color}


def test():
    a = lambda name, n: {"name": name, "download_count": n}
    rel = lambda *assets: [{"assets": list(assets)}]
    # A bot took everything once and three people took an installer.
    assert count(rel(a("App.exe", 3), a("App.AppImage", 2), a("App-x86_64", 1), a("SHA256SUMS", 1), a("latest.json", 90))) == 3
    # Files with their own checksum, and updates that fetch the signature.
    assert count(rel(a("App.deb", 4), a("App.deb.sha256", 1), a("App.tar.gz", 9), a("App.tar.gz.sig", 7))) == 5
    # No list of checksums: every helper file was taken at least once.
    assert count(rel(a("App.rpm", 5), a("App.AppImage", 2), a("App.AppImage.sig", 2))) == 3
    assert count(rel(a("App-source.tar.gz", 7), a("App.apk", 2))) == 2
    assert [short(x) for x in (0, 999, 1000, 12340)] == ["0", "999", "1k", "12.3k"]


if __name__ == "__main__":
    test()
    out = sys.argv[1]
    total = 0
    for repo, color in APPS.items():
        n = count(releases(repo))
        total += n
        with open(os.path.join(out, repo + ".json"), "w") as f:
            json.dump(badge(n, color), f)
        print(repo, n)
    with open(os.path.join(out, "all.json"), "w") as f:
        json.dump(badge(total, "3d444d"), f)
