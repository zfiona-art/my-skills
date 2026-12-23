#!/usr/bin/env python3
"""Offline evidence checks for a Gradle runtime report and a standalone APK. Python 3.9+."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zipfile


def definitions(data, wanted):
    # Use class_defs, not string references. Reject unknown container formats.
    if not re.fullmatch(rb'dex\n0(?:35|37|38|39|40)\x00', data[:8]):
        raise ValueError('Unsupported DEX format. Inspect with Android SDK tools.')
    def u32(pos):
        return struct.unpack_from('<I', data, pos)[0]
    if u32(32) != len(data) or u32(40) != 0x12345678:
        raise ValueError('Invalid DEX header')
    strings, types, count, classes = (u32(i) for i in (60, 68, 96, 100))
    found = set()
    for i in range(count):
        idx = u32(classes + i * 32)
        p = u32(strings + 4 * u32(types + 4 * idx))
        while data[p] & 128:
            p += 1
        desc = data[p+1:data.index(b'\0', p+1)]
        if desc in wanted:
            found.add(desc)
    return found


def resolved(report, variant):
    text = re.sub(r'\x1b\[[0-9;]*m', '', report)
    headers = re.findall(r'^([\w.-]+RuntimeClasspath)(?: - .*?)?$', text, re.M)
    if headers != [variant + 'RuntimeClasspath'] or 'BUILD SUCCESSFUL' not in text or 'BUILD FAILED' in text:
        raise ValueError('Need one complete successful dependencies report for the selected variant')
    selected, direct = {}, set()
    for line in text.splitlines():
        if re.search(r'\bFAILED\b|\(n\)\s*$', line) and '--- ' in line:
            raise ValueError('Unresolved dependency in report')
        edge = re.match(r'^([ |]*)(?:\+|\\)--- (\S+)(.*)$', line)
        if not edge or '(c)' in line:
            continue
        indent, node, tail = edge.groups()
        if node.startswith(':') or ':' not in node:
            continue
        parts = node.split(':')
        name = ':'.join(parts[:2])
        version = parts[2] if len(parts) > 2 else ''
        if ' -> ' in tail:
            target = tail.split(' -> ', 1)[1].split()[0]
            if target == 'project':
                continue
            if ':' in target:
                name, version = target.rsplit(':', 1)
            else:
                version = target
        selected.setdefault(name, set()).add(version)
        if not indent:
            direct.add(name)
    return selected, direct


def find_aapt():
    if shutil.which('aapt'):
        return shutil.which('aapt')
    for home in [os.getenv('ANDROID_SDK_ROOT'), os.getenv('ANDROID_HOME'),
                 Path.home()/'Library/Android/sdk', Path.home()/'Android/Sdk']:
        if home:
            paths = sorted((Path(home)/'build-tools').glob('*/aapt'), reverse=True)
            if paths:
                return str(paths[0])
    raise ValueError('Specify --aapt from Android build-tools')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', required=True, type=Path)
    parser.add_argument('--tree', required=True, type=Path)
    parser.add_argument('--variant', required=True)
    parser.add_argument('--apk', required=True, type=Path)
    parser.add_argument('--package', required=True)
    parser.add_argument('--aapt')
    parser.add_argument('--mapping', type=Path)
    args = parser.parse_args()
    profile = args.profile.read_bytes()
    tree = args.tree.read_bytes()
    cfg = json.loads(profile.decode('utf-8-sig'))
    modules, classes, perms, direct = (cfg[k] for k in ('modules','classes','permissions','direct'))
    if (not isinstance(modules, dict) or not all(isinstance(v, list) for v in (classes, perms, direct))
            or not classes or not all(isinstance(v, str) and v.strip() for v in
            [*classes, *perms, *modules, *modules.values(), *direct]) or set(direct)-set(modules)
            or any(k.count(':') != 1 for k in modules)
            or set(cfg)-{'feature','modules','classes','permissions','direct'}):
        raise ValueError('Invalid profile. Check module keys, pinned versions, direct list and classes.')
    selected, roots = resolved(tree.decode('utf-8-sig', errors='replace'), args.variant)
    checks = []
    def check(kind, name, ok, actual):
        checks.append(dict(check=kind, name=name, ok=bool(ok), actual=actual))
    for name, version in modules.items():
        seen = selected.get(name, set())
        check('version', name, seen == {version}, dict(expected=version, selected=sorted(seen),
                                                       direct=name in roots))
        if name in direct:
            check('direct', name, name in roots, name in roots)
    mapping = {}
    if args.mapping:
        with args.mapping.open(encoding='utf-8') as stream:
            for line in stream:
                if line.startswith((' ', '#')) or ' -> ' not in line:
                    continue
                old, new = line.rstrip().split(' -> ', 1)
                if old in classes:
                    mapping[old] = new.rstrip(':')
    wanted = {c: ('L'+mapping.get(c,c).replace('.','/')+';').encode() for c in classes}
    found = set()
    with zipfile.ZipFile(args.apk) as apk:
        dex = [n for n in apk.namelist() if re.fullmatch(r'classes\d*\.dex', n)]
        if not dex or 'AndroidManifest.xml' not in apk.namelist():
            raise ValueError('Expected standalone APK with DEX files')
        for filename in dex:
            found.update(definitions(apk.read(filename),set(wanted.values())))
    for c, desc in wanted.items():
        check('definition', c, desc in found, mapping.get(c,c) if desc in found else None)
    info = subprocess.check_output([args.aapt or find_aapt(),'dump','badging',str(args.apk)],
                                   text=True,errors='replace',timeout=60)
    pkg = re.search(r"^package: name='([^']+)'",info,re.M)
    if not pkg:
        raise ValueError('Cannot read package identity')
    check('package', args.package, pkg[1] == args.package, pkg[1])
    debuggable = 'application-debuggable' in info.splitlines()
    if args.variant.lower().endswith('release'):
        check('release', 'non-debuggable', not debuggable, {'debuggable': debuggable})
    permissions = set(re.findall(r"^uses-permission(?:-sdk-\d+)?: name='([^']+)'",info,re.M))
    for perm in perms:
        check('permission',perm,perm in permissions,perm in permissions)
    sha = hashlib.sha256()
    with args.apk.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''):
            sha.update(block)
    ok = all(row['ok'] for row in checks)
    print(json.dumps(dict(static_checks_passed=ok,variant=args.variant,sha256=sha.hexdigest(),
                          apk=args.apk.name, debuggable=debuggable,
                          tree=args.tree.name, tree_sha256=hashlib.sha256(tree).hexdigest(),
                          profile=args.profile.name, profile_sha256=hashlib.sha256(profile).hexdigest(),
                          manifest=info.splitlines()[0],checks=checks),ensure_ascii=False,indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, IndexError, TypeError, zipfile.BadZipFile,
            struct.error, subprocess.SubprocessError) as exc:
        print('Incomplete evidence:',exc,file=sys.stderr)
        sys.exit(2)
