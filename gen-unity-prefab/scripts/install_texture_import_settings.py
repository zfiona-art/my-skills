#!/usr/bin/env python3
"""Install the bundled GameRes texture import Editor tool without overwriting project code."""
import argparse
from pathlib import Path
import re


def active_source(path, root):
    return not any(part.startswith('.') or part.endswith('~') for part in path.relative_to(root).parts)


def install(project, dry_run=False):
    project = Path(project).expanduser().resolve()
    if not (project / 'Assets').is_dir() or not (project / 'ProjectSettings').is_dir():
        raise ValueError('Expected a Unity project root containing Assets and ProjectSettings.')

    source = Path(__file__).resolve().parents[1] / 'assets' / 'Editor' / 'TextureImportSettings.cs'
    payload = source.read_bytes()
    if not payload.startswith(b'\xef\xbb\xbf'):
        raise ValueError('Bundled C# source must use UTF-8 with BOM.')

    for existing in (project / 'Assets').rglob('TextureImportSettings.cs'):
        if active_source(existing, project):
            status = 'identical' if existing.read_bytes() == payload else 'project implementation; inspect before adapting'
            print(f'Reused {existing} ({status}). No file written.')
            return existing

    version_file = project / 'ProjectSettings' / 'ProjectVersion.txt'
    version = version_file.read_text() if version_file.is_file() else ''
    match = re.search(r'm_EditorVersion:\s*(\d+)\.(\d+)', version)
    if not match or (int(match[1]), int(match[2])) < (2022, 3):
        raise ValueError('Template targets Unity 2022.3+. Inspect and adapt APIs before using an older or unknown version.')

    target = project / 'Assets' / 'Editor' / 'Import' / 'TextureImportSettings.cs'
    if dry_run:
        print(f'Would install {target}. No file written.')
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as output:
            output.write(payload)
        print(f'Installed {target} (UTF-8 BOM). Let Unity compile, then check its Console.')
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', required=True, help='Unity project root')
    parser.add_argument('--dry-run', action='store_true', help='Check installation without writing')
    args = parser.parse_args()
    try:
        install(args.project, args.dry_run)
    except (OSError, ValueError) as error:
        parser.exit(2, f'{error}\n')


if __name__ == '__main__':
    main()
