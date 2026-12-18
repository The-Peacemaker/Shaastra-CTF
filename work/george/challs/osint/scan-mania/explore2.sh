#!/bin/bash
rm -rf /tmp/extracted && mkdir -p /tmp/extracted
debugfs -R "rdump / /tmp/extracted" /tmp/ext.img 2>&1 | head -20
echo "=== files ==="
find /tmp/extracted -printf "%y %10s %p\n" | head -200
echo "=== lsdel ==="
debugfs -R "lsdel" /tmp/ext.img 2>&1 | head -40
