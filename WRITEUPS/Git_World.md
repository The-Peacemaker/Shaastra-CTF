# Shaastra CTF Writeup — Git World

> **Event:** Shaastra CTF Prelims Round 2  
> **Date solved:** 18 December 2026  
> **Challenge:** osint / Git World (50 pts)  
> **File:** `small_folder.zip`  
> **Flag:** `Shaastra{m@ster_!n_g1t_commit}`

## Challenge description (as given)

> Can you navigate the twists and turns of the file and find the flag?
>
> Download the attached repository and dig through its history. `git log` shows more commits than the latest file content lets on — and there's more than one branch.
>
> Flag format: `Shaastra{...}`

## Step 1 — Extract and inspect the repository

```powershell
Expand-Archive -Path challenge\small_folder.zip -DestinationPath scratch\challs\osint\git-world\extract -Force
cd scratch\challs\osint\git-world\extract\gitquestion
git branch -a
git log --all --oneline --decorate --graph
```

The archive contains a normal Git repository named `gitquestion` with one
working-tree file, `msg.txt`. There are two branches:

```text
* f1d52f5 (side) last commit
| * 7aa8173 (HEAD -> master) tenth commit
...
```

`master` ends at `7aa8173`; the hidden `side` branch has one extra commit
`f1d52f5` ("last commit").

## Step 2 — Read the side branch (last flag part)

```bash
git show side:flag.txt
```

```text
And here is the last part: _g1t_commit}
```

So the flag ends with `_g1t_commit}`.

## Step 3 — Search the full history for the first part

The current `msg.txt` only says "Keep searching for the flag!", but older
commits contain deleted lines. `git log -p --all --reverse` reveals a line
that was added in the seventh commit and deleted again in the eighth:

```bash
git log --all -p --reverse --format='COMMIT %H %s'
```

```diff
COMMIT 90336447b9f0a9973c7a6a642d4aa0bfef1dc278 seventh commit
+Here is the flag for you: Shaastra{m@
```

This gives the first part: `Shaastra{m@`.

## Step 4 — Find the middle part in commit metadata

The fourth commit's blob contains the hint:

```text
This Commit helps you find 2nd part of flag
```

That text was deleted by the fifth commit, so inspect the fourth commit's
metadata directly:

```bash
git log --all --reverse --format='%h %an <%ae> %s'
```

```text
fa82158 user1 <user1@gitworld.example> first commit
820ac67 user2 <user2@gitworld.example> second commit
d02ffa0 user3 <user3@gitworld.example> third commit
5f1fc36 ster_!n <ster--n@gitworld.example> fourth commit
eb1b126 user5 <user5@gitworld.example> fifth commit
...
```

Every commit uses `userN`, except the fourth commit, whose author is
`ster_!n`. Combined with the trailing `m@` of the first part, that spells
`m@ster_!n` (leetspeak for "master in").

The second part is therefore `ster_!n`.

## Step 5 — Reconstruct the flag

```text
First part:  Shaastra{m@
Second part: ster_!n
Last part:   _g1t_commit}

Flag: Shaastra{m@ster_!n_g1t_commit}
```

## Useful checks

```bash
git fsck --full --unreachable --dangling   # no hidden unreachable objects
git log --all --format=raw                 # showed the unusual author name
git show side:flag.txt                     # last part
git show 9033644:msg.txt                   # first part
```

## Flag

```text
Shaastra{m@ster_!n_g1t_commit}
```
