# trouvere

A [Claude Code](https://claude.com/claude-code) skill that finds the best existing implementations of the feature you
are building, takes them apart and brings the best of them into your project.

It researches with Perplexity and GitHub search, shortlists complete products and focused libraries, clones them
read-only (no hooks, no dependencies installed, nothing executed), reads the real code, writes a gap matrix with the
licence of every source, then implements what is better than what you have. A licence never rules a project out: what
cannot be taken as is gets redeveloped, just as complete.

Part of the [koffih skills catalog](https://github.com/koffih/claude-skills).

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/koffih/claude-skill-trouvere/main/install.sh | bash
```

Run the same command again to update. Options go after `bash -s --`: `| bash -s -- --project` installs into the
current project, `| bash -s -- --uninstall` removes it.

## Requirements

- `git` and `python3`. The [GitHub CLI](https://cli.github.com) logged in (`gh auth login`) is optional: without it the
  public search is used, about ten queries a minute.
- Optional: a Perplexity API key, in `PERPLEXITY_API_KEY` or in `~/.config/perplexity/cle.env`. Each question is billed
  by Perplexity to your account. Without a key the skill uses web search.

## Use

```
/trouvere
/trouvere the invoice reminders
/trouvere the calendar module --report
```

With no argument it works on the current feature. `--report` stops after the comparison and changes no code. It also
starts when you simply ask: "look on GitHub for the best way others built this and bring it in".

## Licence

MIT
