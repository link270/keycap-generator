"""Document and background-job helpers shared by the Tk interface and its tests."""
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import export


class Document:
    def __init__(self, path):
        self.data = export.read_json(Path(path))
        _, self.profile_path = export.load_keys(Path(path).resolve())
        self.profile = export.read_json(self.profile_path)
        self.data['profile'] = str(self.profile_path)
        self.path = Path(path).resolve()
        self.dirty = False

    def resolved(self):
        return export.resolve_keys(self.data, self.profile)

    def change_profile(self, path):
        path = Path(path).resolve()
        profile = export.read_json(path)
        candidate = self.data | {'profile': str(path)}
        export.resolve_keys(candidate, profile)
        self.data, self.profile, self.profile_path = candidate, profile, path
        self.dirty = True

    def edit(self, ids, changes):
        candidate = deepcopy(self.data)
        missing = set(ids) - self.resolved().keys()
        if missing:
            raise ValueError(f'Unknown keys: {sorted(missing)}')
        for entry in candidate['keys']:
            if entry['id'] in ids:
                entry['settings'] = entry.get('settings', {}) | changes
        export.resolve_keys(candidate, self.profile)
        self.data = candidate
        self.dirty = True

    def duplicate(self, key, new_id):
        candidate = deepcopy(self.data)
        original = next(entry for entry in candidate['keys'] if entry['id'] == key)
        candidate['keys'].append(deepcopy(original) | {'id': new_id})
        candidate['expected_count'] = len(candidate['keys'])
        export.resolve_keys(candidate, self.profile)
        self.data, self.dirty = candidate, True

    def remove(self, ids):
        candidate = deepcopy(self.data)
        candidate['keys'] = [entry for entry in candidate['keys'] if entry['id'] not in ids]
        candidate['expected_count'] = len(candidate['keys'])
        export.resolve_keys(candidate, self.profile)
        self.data, self.dirty = candidate, True

    def save(self, path):
        path = Path(path).resolve()
        self.resolved()
        if path == self.profile_path:
            raise ValueError('Save configurations separately from profile files.')
        try:
            profile = os.path.relpath(self.profile_path, path.parent)
        except ValueError:  # Different Windows drives cannot form a relative path.
            profile = str(self.profile_path)
        data = self.data | {'profile': profile}
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, suffix='.tmp', delete=False) as file:
                temporary = Path(file.name)
                json.dump(data, file, indent=2, allow_nan=False)
                file.write('\n')
            temporary.replace(path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        self.path, self.dirty = path, False

    def snapshot(self, folder):
        """Persist the exact job inputs so exported manifest hashes remain auditable."""
        self.resolved()
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=False)
        (folder/'profile.json').write_text(json.dumps(self.profile, indent=2)+'\n', encoding='utf-8')
        path = folder/'config.json'
        path.write_text(json.dumps(self.data | {'profile': 'profile.json'}, indent=2)+'\n', encoding='utf-8')
        return path


def parse_fields(values):
    result = {}
    for name, text in values.items():
        if isinstance(export.DEFAULTS[name], str):
            result[name] = text
        else:
            try:
                result[name] = float(text)
                if result[name].is_integer():
                    result[name] = int(result[name])
            except ValueError:
                raise ValueError(f'{name}: enter a number in millimeters (row and key units are exceptions)') from None
    return result


def export_job(config, ids, output, executable, replace, emit):
    command = [sys.executable, '-u', str(export.ROOT/'scripts/export.py'), '--config', str(config),
               '--output', str(output), '--openscad', executable, '--keys', *ids]
    if replace:
        command.append('--force')
    options = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding='utf-8', errors='replace',
                          env=os.environ | {'PYTHONIOENCODING': 'utf-8'}, **options) as process:
        for line in process.stdout:
            emit(line.rstrip())
        if process.wait():
            raise ValueError('Export failed. The log above identifies the key and problem. Existing exports were retained if rendering failed.')


def preview_job(params, part, upright, destination, executable):
    """Use the real OpenSCAD model; previews are illustrative, not mesh validation."""
    export.validate(params)
    allowed = {'assembled', *export.export_parts('preview', params)}
    if part not in allowed:
        raise ValueError(f'Part {part!r} is unavailable for this key')
    settings = params | {'part': part}
    if upright:
        settings['orientation'] = 'upright'
    command = [executable, '--hardwarnings', '--preview', '--imgsize=440,340', '--projection=o',
               '--autocenter', '--viewall', '--colorscheme=Tomorrow', '-o', str(destination)]
    for name, value in settings.items():
        command += ['-D', f'{name}={json.dumps(value, ensure_ascii=True, allow_nan=False)}']
    options = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
    result = subprocess.run(command+[str(export.MODEL)], capture_output=True, text=True,
                            errors='replace', timeout=180, **options)
    log = result.stdout+result.stderr
    if result.returncode or re.search(r'\b(?:ERROR|WARNING):', log) or not Path(destination).is_file():
        raise ValueError(f'OpenSCAD preview failed. Check the executable and settings.\n{log}')
    return log
