#!/usr/bin/env python3
"""One sourced research question to the Perplexity Agent API.

  perplexity.py "question" [--effort fast|low|medium|high]

The key comes from PERPLEXITY_API_KEY, else from the file named by PERPLEXITY_CLE_ENV
(default ~/.config/perplexity/cle.env, a `PERPLEXITY_API_KEY=...` line). It is never printed or passed on a command
line. Exit 2: no key (use web search instead). Exit 1: the API failed."""
import json, os, sys, time, urllib.error, urllib.request

URL = "https://api.perplexity.ai/v1/agent"


def key():
    if os.environ.get("PERPLEXITY_API_KEY"):
        return os.environ["PERPLEXITY_API_KEY"]
    try:
        with open(os.path.expanduser(os.environ.get("PERPLEXITY_CLE_ENV", "~/.config/perplexity/cle.env"))) as f:
            for line in f:
                name, sep, value = line.strip().removeprefix("export ").partition("=")
                if sep and name == "PERPLEXITY_API_KEY":
                    return value.strip().strip("\"'")
    except OSError:
        pass
    return ""


def render(data):
    text, sources = [], []
    for item in data.get("output", []):
        if item.get("type") == "message":
            text += [c.get("text", "") for c in item.get("content", [])]
        if item.get("type") == "search_results":
            sources += [r.get("url") for r in item.get("results", []) if r.get("url")]
    cost = ((data.get("usage") or {}).get("cost") or {}).get("total_cost")
    return "\n".join(text).strip(), list(dict.fromkeys(sources)), cost


def main(argv):
    effort = "medium"
    if "--effort" in argv:
        i = argv.index("--effort")
        effort, argv = "".join(argv[i + 1:i + 2]), argv[:i] + argv[i + 2:]
    if len(argv) != 1 or effort not in ("fast", "low", "medium", "high"):
        print(__doc__, file=sys.stderr)
        return 1
    k = key()
    if not k:
        print("no Perplexity key: use web search instead", file=sys.stderr)
        return 2
    req = urllib.request.Request(URL, data=json.dumps({"effort": effort, "input": argv[0]}).encode(),
                                 headers={"Authorization": "Bearer " + k, "Content-Type": "application/json",
                                          "User-Agent": "trouvere"})
    for attempt in (1, 2, 3):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                text, sources, cost = render(json.load(r))
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(20 * attempt)
                continue
            print(f"Perplexity refused (HTTP {e.code}): {e.read()[:200].decode(errors='replace')}", file=sys.stderr)
            return 1
        except (OSError, ValueError) as e:
            print(f"Perplexity unreachable: {e}", file=sys.stderr)
            return 1
    if not text:
        print("empty answer from Perplexity", file=sys.stderr)
        return 1
    print(text)
    print("\nSources:\n" + "\n".join(sources[:20]))
    print(f"\ncost: {cost} USD", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
