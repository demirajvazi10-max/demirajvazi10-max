"""Keeps the "Latest" line of the profile README up to date.

Looks at every public repository of the owner, finds the newest published release
(not a draft, not a pre-release) and, when it is newer than the one named in the
README's LATEST marker, rewrites the line between the markers. A line written by
hand stays as long as its release is still the newest one.
"""
import json, os, re, urllib.request

OWNER = "demirajvazi10-max"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README = "README.md"

# tag prefixes used in Ultra-Creative-suite (one repository, several apps)
APPS = {
    "video": "Ultra Video Editor", "audio": "Ultra Audio Editor", "studio": "Ultra Studio",
    "composer": "Ultra Composer", "record": "Ultra Record", "captions": "Ultra Captions",
    "cast": "Ultra Cast", "player": "Ultra Player",
}

# how each repository is called in text
NAMES = {
    "UltraIDevice": "Ultra iDevice", "ultraYoutubeDownloader": "Ultra YouTube Downloader",
    "UltraTalkingPulse": "Ultra Talking Pulse", "Ultra-AudioDescription-Maker": "Ultra Audio Description Maker",
    "ai-camera-fan-edition": "AI Camera", "UltraShield": "Ultra Shield", "Ultra-Accessible-Kit": "Ultra Accessible Kit",
}


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": OWNER})
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def app_name(repo, rel):
    tag = rel["tag_name"]
    m = re.match(r"^([a-z]+)-v(.+)$", tag)
    if m and m.group(1) in APPS:
        return f"{APPS[m.group(1)]} {m.group(2)}"
    version = re.sub(r"^v", "", tag)
    name = (rel.get("name") or "").strip()
    if name and name != tag:
        return name
    if repo["name"] in NAMES:
        return f"{NAMES[repo['name']]} {version}"
    pretty = re.sub(r"[-_]+", " ", repo["name"])
    pretty = re.sub(r"([a-z])([A-Z])", r"\1 \2", pretty).strip()
    return f"{pretty} {version}"


def main():
    newest = None
    repos = get(f"https://api.github.com/users/{OWNER}/repos?per_page=100&type=owner")
    for repo in repos:
        if repo.get("fork") or repo.get("private") or repo["name"] == OWNER:
            continue
        try:
            releases = get(f"https://api.github.com/repos/{OWNER}/{repo['name']}/releases?per_page=10")
        except Exception as e:  # a repository without releases, or a hiccup
            print("skip", repo["name"], e)
            continue
        for rel in releases:
            if rel.get("draft") or rel.get("prerelease") or not rel.get("published_at"):
                continue
            if newest is None or rel["published_at"] > newest[1]["published_at"]:
                newest = (repo, rel)
            break  # releases come newest first

    if newest is None:
        print("no releases found")
        return
    repo, rel = newest
    key = f"{repo['name']}/{rel['tag_name']}"
    text = open(README, encoding="utf-8").read()
    m = re.search(r"<!-- LATEST:START tag=(.*?) -->\n(.*?)\n<!-- LATEST:END -->", text, re.S)
    if not m:
        print("markers missing")
        return
    if m.group(1) == key:
        print("already up to date:", key)
        return
    date = rel["published_at"][:10]
    line = f"🆕 **Latest: [{app_name(repo, rel)}]({rel['html_url']})**, released {date}."
    new = f"<!-- LATEST:START tag={key} -->\n{line}\n<!-- LATEST:END -->"
    text = text[: m.start()] + new + text[m.end():]
    open(README, "w", encoding="utf-8").write(text)
    print("updated to", key)


if __name__ == "__main__":
    main()
