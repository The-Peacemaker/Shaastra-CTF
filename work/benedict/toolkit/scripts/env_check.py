#!/usr/bin/env python3
"""Check which CTF tools and Python packages are available on this machine."""
import importlib.util
import shutil
import sys

BINARIES = [
    # core / networking
    'git', 'gh', 'python', 'pip', 'node', 'npm', 'curl', 'jq', 'nc', 'ncat',
    'nmap', 'openssl', '7z', 'tar', 'docker', 'wsl', 'ssh', 'scp',
    # web
    'ffuf', 'gobuster', 'dirsearch', 'feroxbuster', 'sqlmap', 'nikto', 'httpx',
    'katana', 'nuclei', 'subfinder', 'dalfox', 'waybackurls', 'gau', 'wpscan',
    # crypto / reversing / pwn
    'hashcat', 'john', 'hydra', 'strings', 'objdump', 'readelf', 'nm', 'gdb',
    'checksec', 'ROPgadget', 'r2', 'radare2', 'ghidra', 'binwalk', 'tshark',
    'steghide', 'exiftool', 'zsteg', 'stegseek', 'foremost', 'ruby', 'php',
    'java', 'javac', 'go', 'cargo', 'adb', 'frida', 'jadx', 'apktool',
]

PACKAGES = [
    'requests', 'Crypto', 'cryptography', 'gmpy2', 'sympy', 'numpy', 'PIL',
    'bs4', 'pwn', 'z3', 'scapy', 'cv2', 'web3', 'angr', 'qrcode', 'pyzbar',
]


def main() -> int:
    print('== binaries ==')
    present = 0
    for name in BINARIES:
        path = shutil.which(name)
        if path:
            present += 1
            print(f'[ok] {name:<12} {path}')
        else:
            print(f'[--] {name:<12} missing')
    print(f'\n{present}/{len(BINARIES)} binaries available\n')

    print('== python packages ==')
    have = 0
    py = sys.executable
    print(f'python: {py}')
    for mod in PACKAGES:
        try:
            spec = importlib.util.find_spec(mod)
        except (ImportError, ValueError):
            spec = None
        if spec is not None:
            have += 1
            print(f'[ok] {mod}')
        else:
            print(f'[--] {mod}')
    print(f'\n{have}/{len(PACKAGES)} packages available')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
