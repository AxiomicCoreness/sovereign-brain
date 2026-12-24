# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

import json
import plistlib
import zipfile
from pathlib import Path


def inspect_ipa(filename):
    path = Path(filename)
    if not path.is_file():
        return {
            'valid_ipa': False,
            'error': 'File not found',
            'path': str(path),
        }
    if not zipfile.is_zipfile(path):
        with open(path, 'rb') as f:
            preview = f.read(512).decode('utf-8', errors='replace')
        return {
            'valid_ipa': False,
            'bytes': path.stat().st_size,
            'error': 'Not an IPA/ZIP archive. No executable recovered.',
            'preview': preview,
        }

    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        candidates = sorted(
            name for name in names
            if name.startswith('Payload/')
            and name.endswith('.app/Info.plist')
            and name.count('/') == 2
        )
        if not candidates:
            raise ValueError('Missing Payload/<app>.app/Info.plist')

        apps = []
        for name in candidates:
            entry = archive.getinfo(name)
            if entry.file_size > 4 * 1024 * 1024:
                raise ValueError('App metadata exceeds inspection limit')
            with archive.open(name) as f:
                data = f.read(4 * 1024 * 1024 + 1)
            if len(data) > 4 * 1024 * 1024:
                raise ValueError('App metadata exceeds inspection limit')
            info = plistlib.loads(data)
            if not isinstance(info, dict):
                raise ValueError('App metadata must be a dictionary')

            executable = info.get('CFBundleExecutable', '')
            if not isinstance(executable, str):
                raise ValueError('Invalid executable name')
            executable_path = name.rsplit('/', 1)[0] + '/' + executable
            apps.append({
                'name': info.get('CFBundleDisplayName') or info.get('CFBundleName'),
                'bundle_id': info.get('CFBundleIdentifier'),
                'version': info.get('CFBundleShortVersionString'),
                'minimum_ios': info.get('MinimumOSVersion'),
                'platforms': info.get('CFBundleSupportedPlatforms'),
                'executable': executable,
                'executable_present': bool(executable) and executable_path in names,
            })

        return {
            'valid_ipa_structure': True,
            'apps': apps,
            'archive_entries': len(archive.infolist()),
            'note': 'Metadata inspection only; no execution, decompilation, or signature verification.',
        }


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Inspect IPA metadata without executing it.')
    parser.add_argument('ipa', nargs='?', help='IPA path; omit to open the graphical frontend')
    args = parser.parse_args()

    if args.ipa:
        try:
            result = inspect_ipa(args.ipa)
        except Exception as error:
            print(json.dumps({'error': str(error)}, indent=2))
            return 1
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        return 0 if result.get('valid_ipa_structure') else 1

    # Tk is needed only for the graphical frontend.
    # Linux: python3-tk (Debian/Ubuntu) or python3-tkinter (Fedora).
    try:
        import tkinter as tk
        from tkinter import filedialog, scrolledtext
    except ImportError:
        parser.exit(
            1,
            'Tkinter is unavailable. On Debian/Ubuntu install python3-tk,\n'
            'or use the terminal: python ipa_frontend.py /path/to/app.ipa\n',
        )

    try:
        root = tk.Tk()
    except tk.TclError as error:
        parser.exit(
            1,
            f'Cannot open the graphical frontend: {error}\n'
            'Use: python ipa_frontend.py /path/to/app.ipa\n',
        )

    root.title('IPA Inspector — independent Python frontend')
    root.geometry('850x600')
    tk.Label(
        root,
        text='IPA metadata inspector — not iOS, Dopamine, or a jailbreak',
        pady=12,
    ).pack()

    def open_ipa():
        filename = filedialog.askopenfilename(
            filetypes=[('IPA archives', '*.ipa'), ('All files', '*')]
        )
        if not filename:
            return
        try:
            result = inspect_ipa(filename)
        except Exception as error:
            result = {'error': str(error)}
        output.delete('1.0', tk.END)
        output.insert(tk.END, json.dumps(result, indent=2, ensure_ascii=False, default=str))

    tk.Button(root, text='Open IPA', command=open_ipa).pack()
    output = scrolledtext.ScrolledText(root, wrap=tk.WORD)
    output.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
    root.mainloop()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
