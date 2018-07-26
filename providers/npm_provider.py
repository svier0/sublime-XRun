import os
import json
import shutil
import sublime

SETTINGS_FILE = 'xrun.sublime-settings'

_LOCK_PM_MAP = [
    ('bun.lock', 'bun'),
    ('pnpm-lock.yaml', 'pnpm'),
    ('package-lock.json', 'npm'),
]

_PM_ORDER = ('bun', 'pnpm', 'npm')


class NpmProvider:
    name = 'npm'

    @staticmethod
    def detect(path):
        return os.path.isfile(os.path.join(path, 'package.json'))

    def __init__(self, path):
        self.path = path
        self._load()

    def _load(self):
        p = os.path.join(self.path, 'package.json')
        with open(p, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.scripts = data.get('scripts', {})
        self.pms = self._resolve_pms()

    def _resolve_pms(self):
        for lock, name in _LOCK_PM_MAP:
            if os.path.isfile(os.path.join(self.path, lock)):
                info = self._pm_info(name)
                if info['exec']:
                    return [info]
                return []

        available = []
        for name in _PM_ORDER:
            info = self._pm_info(name)
            if info['exec']:
                available.append(info)
        return available

    def _pm_info(self, name):
        settings = sublime.load_settings(SETTINGS_FILE)
        exe = settings.get(f'{name}_path', '').strip()
        if exe and shutil.which(exe):
            return {'name': name, 'exec': exe}
        exe = shutil.which(name)
        if exe:
            return {'name': name, 'exec': exe}
        return {'name': name, 'exec': None}

    def autorun_cmd(self, script_name):
        if script_name not in self.scripts:
            return None
        if not self.pms:
            return None
        pm = self.pms[0]
        return (f'{pm["exec"]} run {script_name}', self.path)

    def groups(self):
        result = []
        for pm in self.pms:
            keys = list(self.scripts.keys())
            cmds = [f'{pm["name"]} run {k}' for k in keys]
            result.append({
                'label': f'{pm["name"]}  ({self.path})',
                'commands': cmds,
                'exec_map': {
                    c: f'{pm["exec"]} run {k}' for c, k in zip(cmds, keys)
                },
                'cwd': self.path,
            })
        return result
