#!/bin/bash
set -x
IMG=/mnt/c/Users/bened/Downloads/IIT-CTF/scratch/challs/osint/scan-mania/x/diskkkk.img
dd if="$IMG" of=/tmp/ext.img bs=512 skip=2048 count=202752 status=none
file /tmp/ext.img
debugfs -r -R "ls -l /" /tmp/ext.img 2>/dev/null
echo "=== recursive ls via debugfs rdump ==="
mkdir -p /tmp/extracted
debugfs -r -R "rdump / /tmp/extracted" /tmp/ext.img 2>/dev/null
find /tmp/extracted -printf "%y %10s %p\n" | head -200
