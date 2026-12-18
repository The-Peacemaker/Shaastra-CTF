# Shaastra CTF — Team Repo

Scripts, tools and writeups we actually used or wrote during the event.

> **Keep this repo PRIVATE until the event is over.** Nothing here should be public while it contains flags.

## What goes in here

```
writeups/<category>/<challenge>/   solve scripts, notes and flags for challenges we worked on
scripts/                           helper scripts we actually used/wrote during the event
```

Nothing is pre-populated — folders are added per challenge as we go.
Local scratch and pre-built helpers stay in `scratch/` (gitignored, never pushed).

## Safety guard

`.githooks/pre-push` blocks a push if the repo becomes public while `.ctf-event-active` exists.
Enable once per clone:

```powershell
git config core.hooksPath .githooks
```

## After the event ends

```powershell
git add -A; git commit -m "Final submission"; git push
Remove-Item .ctf-event-active
git add -A; git commit -m "End of event"; git push
gh repo edit The-Peacemaker/Shaastra-CTF --visibility public --accept-visibility-change-consequences
```

Then send the repo link before the Google Form closes.
