# Project rules

## Pull requests

@.claude/shared-rules.md

The shared rules above are synced from `HomeAssDonkey/claude-repo-template`; change them there. If they didn't load: never push to `main`, never merge; the owner merges.

A change to the integration bumps `version` in `custom_components/spellbook/manifest.json` and goes under a heading that is exactly that version in `CHANGELOG.md`. After the merge, the Release action makes the GitHub release that HACS shows.

## Privacy

This repo is public. Never put anything about a real home in it: no names of people, wands, devices, areas or networks, no addresses and no entity IDs from a real setup. Tests and examples use made-up names such as "Wand 1". Check the whole diff, commit messages and pull request text for this before every push.

## Tests

With Python 3.14: `pip install -r requirements-test.txt`, then `pytest`.

## Permissions

- This repo is public, so its Claude Code `.claude/settings.json` holds only the push-guard hook, no push-permission rules. When a task needs `git push` or a pull request and pushing isn't already allowed in the session, ask the user at the start of that session whether to add the git-push rule: allow branch pushes, creating branches and pull requests; block force-pushes, pushes to `main` or `master`, deletes and merges. Don't push until they say yes.
