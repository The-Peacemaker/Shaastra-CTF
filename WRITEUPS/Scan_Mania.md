# Shaastra CTF Writeup — Scan Mania

> **Event:** Shaastra CTF Prelims Round 2  
> **Date solved:** 18 December 2026  
> **Challenge:** osint / Scan Mania (173 pts)  
> **Flag:** `Shaastra{Th!s_1s_the_fl@g}`

## Challenge description (as given)

> We found a disk while surfing through the internet. Analyze it.
>
> Flag format: `Shaastra{...}`  
> Download: `diskkkk.zip`

## Step 1 — Identify the disk image

```bash
$ unzip disskkkk.zip        # -> disskkkk.img (100 MiB)
$ file disskkkk.img
diskkkk.img: DOS/MBR boot sector; partition 1: ID=0x83, startsector 2048, 202752 sectors
```

One Linux (ext4) partition at LBA 2048 (offset 1 MiB). No plain flag in the
raw image (`strings` finds only random `*{...}` noise) — the flag is in files.

## Step 2 — Extract the partition without mounting

Loop-mounting inside the available WSL was unreliable, so carve the partition
out and read it with `debugfs` (read-only ext4 access, no mount needed):

```bash
dd if=diskkkk.img of=/tmp/ext.img bs=512 skip=2048 count=202752
debugfs -R "ls -l -p /" /tmp/ext.img
#  /Desktop/  /Documents/  /Music/  /Pictures/
debugfs -R "rdump / /tmp/extracted" /tmp/ext.img
```

Extracted tree (most of it is decoy filler — recipes, a travel diary, a
motivational-quote script, a music file):

```text
Desktop/   notasecret.sh, adder.exe, a.out
Documents/ my diary.txt, funnyspeech.txt, oishimono ga tabetayi.txt (cookies)
Music/     Mzg1ODMxNTIzMzg1ODM3_JzthsfvUY24.MP3
Pictures/  window.png, flag
```

## Step 3 — Triage the "pictures"

```bash
file Pictures/*
Pictures/flag:       data        (746,710 bytes, high entropy)
Pictures/window.png: data        (4,494,266 bytes, high entropy)
```

Neither "magic" matches its name. The first bytes tell the truth:

```text
00 00 00 18 66 74 79 70 68 65 69 63 ...  →  "ftypheic"
```

Both files are **HEIC photos** (OnePlus 11R EXIF) with misleading names.
`strings` on `window.png` shows normal EXIF/XMP metadata — plus one long
base64-looking string that does not belong:

```text
Vm14U1MySXlSa2RpUm14VllXdEtjVmxzVmxwTk1WcHlXa2MxYUZJd01UUlVNR2h2WVcxU05rMUVhejA9
```

## Step 4 — Peel the base64 layers (window.png metadata)

Decoding repeatedly (5 layers) yields the first half of the flag:

```text
Vm14U1My...  →  VmxSS2Iy...  →  VlRKb2FGbFlU...  →  VTJoaFlYTjBjbUY3...
→  U2hhYXN0cmF7VGghc18xcw==  →  Shaastra{Th!s_1s
```

## Step 5 — Convert the HEICs and look at them

```bash
pip install pillow-heif
# pillow_heif register_heif_opener(); Image.open(...).save("*.jpg")
```

- `window.png` → a photo of a mesh window screen. (Its pixels are a red
  herring; the payload was in its metadata.)
- `Pictures/flag` → a handwritten note on paper reading:

```text
_the_fl@g}
```

## Step 6 — Combine

```text
Shaastra{Th!s_1s  +  _the_fl@g}  =  Shaastra{Th!s_1s_the_fl@g}
```

Flag submitted on the platform: `Flag successfully submitted!`.

## Dead ends

- `strings` on the raw disk / `flagfinder` over the whole image: no plain
  flag — it is split between HEIC metadata (base64-wrapped) and a photo.
- Trusting extensions: `.png` and the extensionless `flag` are both HEIC;
  converting them (rather than staring at hex) reveals the second half.
- The MP3 (`..._JzthsfvUY24.MP3`), `adder.exe`/`a.out`, and the Documents
  text files are decoys; nothing in them is needed once the two HEICs are read.

## Flag

```text
Shaastra{Th!s_1s_the_fl@g}
```
