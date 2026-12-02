"""Automated repository secret scanner."""

import os
import re

PATTERNS = [
    (re.compile(r'(?i)(api[_-]?key|secret[_-]?key|password|token)\s*[:=]\s*["\'](?!(?:railopt|change|test|fake|dev|demo|sqlite|change-this))[^\'"]{12,}["\']'), 'Hardcoded Secret'),
    (re.compile(r'-----BEGIN (?:RSA|OPENSSH|DSA|EC|PGP)? PRIVATE KEY-----'), 'Private Key Header'),
    (re.compile(r'ghp_[A-Za-z0-9]{36}'), 'GitHub Token'),
    (re.compile(r'AIza[0-9A-Za-z-_]{35}'), 'Google API Key'),
    (re.compile(r'AKIA[0-9A-Z]{16}'), 'AWS Access Key'),
]

root_dir = '.'
findings = []

for dirpath, dirnames, filenames in os.walk(root_dir):
    dirnames[:] = [d for d in dirnames if d not in ['.git', 'node_modules', '.pytest_cache', '__pycache__', 'dist', '.vite']]
    for f in filenames:
        if f.endswith(('.py', '.js', '.jsx', '.json', '.md', '.yml', '.yaml', '.ini', '.html', '.css', '.env.example')):
            filepath = os.path.join(dirpath, f)
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as file:
                for idx, line in enumerate(file, 1):
                    for pat, desc in PATTERNS:
                        if pat.search(line):
                            findings.append((filepath, idx, desc, line.strip()))

if findings:
    print(f"FAILED: {len(findings)} potential secrets detected:")
    for filepath, idx, desc, line in findings:
        print(f"  {filepath}:{idx} [{desc}] -> {line[:60]}...")
else:
    print("SUCCESS: 0 real credentials detected in tracked files.")
