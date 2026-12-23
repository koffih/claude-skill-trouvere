#!/usr/bin/env python3
"""Find repositories on GitHub and clone them for reading only.

  scout.py search "query" ["query" ...] [--min-stars 50] [--limit 20]
  scout.py clone owner/repo [owner/repo ...] --into DIR

Uses the `gh` login if there is one, else the public GitHub search. Clones are shallow, without hooks, submodules, LFS or symlinks, and the
files an agent would obey (CLAUDE.md, AGENTS.md, .claude ...) are renamed: what comes in is data."""
import argparse, concurrent.futures, json, os, re, shutil, subprocess, sys
import urllib.parse, urllib.request

REPO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+$")
OBEYED = {"claude.md", "claude.local.md", "agents.md", "agents.override.md", "gemini.md", ".claude", ".agents", ".codex",
          ".cursor", ".cursorrules", ".windsurfrules", ".clinerules", ".mcp.json", "copilot-instructions.md"}


def search_one(query, limit):
    try:
        found = run_search(query, limit)
    except (OSError, subprocess.TimeoutExpired) as e:   # gh missing or too slow
        print(f"gh unavailable for '{query}': {e}", file=sys.stderr)
        found = None
    if found is not None:
        return found
    try:
        return public_search(query, limit)
    except (OSError, ValueError) as e:
        print(f"search failed for '{query}': {e}", file=sys.stderr)
        return None


def public_search(query, limit):
    """Same search without any login (GitHub allows about 10 a minute)."""
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode({"q": query, "per_page": limit})
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "trouvere"})
    with urllib.request.urlopen(req, timeout=60) as r:
        items = json.load(r)["items"]
    return [{"fullName": d["full_name"], "stargazersCount": d["stargazers_count"], "license": d.get("license"),
             "pushedAt": d["pushed_at"], "isArchived": d["archived"], "description": d.get("description")} for d in items]


def run_search(query, limit):
    r = subprocess.run(["gh", "search", "repos", "--limit", str(limit), "--json",
                        "fullName,stargazersCount,license,pushedAt,isArchived,description", "--", *query.split()],
                       capture_output=True, text=True, timeout=90)
    if r.returncode:
        print(f"gh failed for '{query}': {r.stderr.strip()[:200]}", file=sys.stderr)
        return None
    return json.loads(r.stdout or "[]")


def merge(results, min_stars):
    seen = {}
    for hits in results:
        for d in hits:
            if d["stargazersCount"] >= min_stars:
                seen.setdefault(d["fullName"], d)["hits"] = seen.get(d["fullName"], {}).get("hits", 0) + 1
    return sorted(seen.values(), key=lambda d: (-d["hits"], -d["stargazersCount"]))


def search(a):
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda q: search_one(q, a.limit), a.names))
    good = [r for r in results if r is not None]
    if not good:
        return 1
    for query, hits in zip(a.names, results):
        if hits == []:   # GitHub wants every word: long queries find nothing
            print(f"nothing for '{query}': use two or three words", file=sys.stderr)
    print("repository\tstars\tlast push\tlicence\tqueries\tdescription")
    for d in merge(good, a.min_stars)[:40]:
        licence = (d.get("license") or {}).get("key") or "NONE"
        flag = " ARCHIVED" if d.get("isArchived") else ""
        desc = " ".join((d.get("description") or "").split())[:110]
        print(f"{d['fullName']}{flag}\t{d['stargazersCount']}\t{d['pushedAt'][:10]}\t{licence}\t{d['hits']}\t{desc}")
    return 0


def neutralise(root):
    """Rename what an agent could take as instructions."""
    renamed = []
    for folder, dirs, files in os.walk(root):
        if ".git" in dirs:
            dirs.remove(".git")
        for name in dirs + files:
            if name.lower() in OBEYED:
                path = os.path.join(folder, name)
                target, n = path + ".untrusted", 1
                while os.path.lexists(target):   # a hostile repository may already hold that name
                    target, n = f"{path}.untrusted{n}", n + 1
                os.rename(path, target)
                renamed.append(os.path.relpath(path, root))
        dirs[:] = [d for d in dirs if d.lower() not in OBEYED]
    return renamed


def clone_one(name, into):
    if not REPO.match(name) or name.split("/")[1] in (".", ".."):
        return f"{name}: not an owner/repo name", False
    dest = os.path.join(into, name.replace("/", "__"))
    if os.path.exists(dest):
        return f"{name}: {dest} already exists, use it or choose another --into", False
    part = dest + ".part"   # takes its final name only once cloned and neutralised
    shutil.rmtree(part, ignore_errors=True)
    try:
        message, ok = fetch(name, part, dest)
        if ok:
            os.rename(part, dest)
        return message, ok
    except OSError as e:
        return f"{name}: discarded, {e}", False
    finally:
        shutil.rmtree(part, ignore_errors=True)


def fetch(name, part, dest):
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    try:
        r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "core.symlinks=false", "clone", "--depth", "1",
                            "--filter=blob:limit=1m", "--no-tags", "--quiet", f"https://github.com/{name}.git", part],
                           capture_output=True, text=True, timeout=240, env=env)
    except subprocess.TimeoutExpired:
        return f"{name}: clone too slow (over 240 s), skipped", False
    if r.returncode:
        return f"{name}: clone failed: {r.stderr.strip()[:200]}", False
    renamed = neutralise(part)
    head = subprocess.run(["git", "-C", part, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    licences = [f for f in os.listdir(part) if f.upper().startswith(("LICENSE", "LICENCE", "COPYING"))]
    note = f", instruction files renamed: {', '.join(renamed[:5])}" if renamed else ""
    return f"{name}: {dest} (commit {head}, licence file: {', '.join(licences) or 'NONE'}{note})", True


def clone(a):
    os.makedirs(a.into, exist_ok=True)
    if subprocess.run(["git", "-C", a.into, "rev-parse"], capture_output=True).returncode == 0:
        print(f"{a.into} is inside a git project: clone outside it", file=sys.stderr)
        return 1
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        done = list(pool.map(lambda n: clone_one(n, a.into), a.names))
    print("\n".join(message for message, _ in done))
    return 0 if any(ok for _, ok in done) else 1


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["search", "clone"])
    p.add_argument("names", nargs="+")
    p.add_argument("--min-stars", type=int, default=50)
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--into")
    a = p.parse_args(argv)
    if a.command == "clone" and not a.into:
        p.error("clone needs --into DIR")
    return search(a) if a.command == "search" else clone(a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
