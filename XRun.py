import sys
import os

_providers_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'providers')
if _providers_dir not in sys.path:
    sys.path.insert(0, _providers_dir)

import sublime
import sublime_plugin
import subprocess
import inspect
import npm_provider
import cargo_provider

SETTINGS_FILE = 'xrun.sublime-settings'


def log(*args):
    caller = inspect.currentframe().f_back
    print(f"XRun [{caller.f_lineno}]:", *args)

PROVIDERS = [
    npm_provider.NpmProvider,
    cargo_provider.CargoProvider,
]


class XrunCommand(sublime_plugin.WindowCommand):
    def run(self, paths=[], dirs=[], files=[], autorun=""):
        target = self._resolve_target(paths, dirs, files)
        if not target:
            return

        target_dir, found = target

        if autorun:
            self._run_autorun(found, autorun)
            return

        self._show_groups(target_dir, found)

    def _get_target_dir(self, paths, dirs, files):
        if dirs:
            return dirs[0]
        elif files:
            return os.path.dirname(files[0])
        elif paths:
            p = paths[0]
            return p if os.path.isdir(p) else os.path.dirname(p)
        elif self.window.active_view() and self.window.active_view().file_name():
            return os.path.dirname(self.window.active_view().file_name())
        return None

    def _resolve_target(self, paths, dirs, files):
        target_dir = self._get_target_dir(paths, dirs, files)
        if not target_dir:
            sublime.error_message("XRun: 无法确定目标目录")
            return None

        found = self._scan(target_dir)
        if not found:
            sublime.error_message("XRun: 未找到项目")
            return None

        return (target_dir, found)

    def _scan(self, start_dir):
        projects = []
        path = start_dir
        visited = set()
        while path and path not in visited:
            visited.add(path)
            active = [cls(path) for cls in PROVIDERS if cls.detect(path)]
            if active:
                projects.append(active)
            parent = os.path.dirname(path)
            if parent == path:
                break
            path = parent
        return projects

    def _run_autorun(self, found, autorun):
        for level in found:
            for p in level:
                if isinstance(p, npm_provider.NpmProvider):
                    cmd = p.autorun_cmd(autorun)
                    if cmd:
                        self._exec(*cmd)
                        return

    def _show_groups(self, target_dir, found):
        self._build_groups(found)
        if not self.groups:
            sublime.error_message("XRun: 没有可执行的命令")
            return
        self.target_dir = target_dir
        labels = [g['label'] for g in self.groups]
        self.window.show_quick_panel(labels, self._on_group_selected)

    def _build_groups(self, found):
        self.groups = []
        for level in found:
            for p in level:
                self.groups.extend(p.groups())

    def _on_group_selected(self, index):
        if index < 0:
            return
        self._selected = self.groups[index]
        self.window.show_quick_panel(self._selected['commands'], self._on_command_selected)

    def _on_command_selected(self, index):
        if index < 0:
            return
        cmd = self._selected['commands'][index]
        full = self._selected['exec_map'].get(cmd, cmd)
        self._exec(full, self._selected['cwd'])

    def _exec(self, cmd, cwd):
        full = f'cmd /k "cd "{cwd}" & {cmd}"'
        log(full)
        subprocess.Popen(full)

    def is_visible(self, paths=[], dirs=[], files=[]):
        target_dir = self._get_target_dir(paths, dirs, files)
        if not target_dir:
            return False
        return self._quick_scan(target_dir)

    def _quick_scan(self, start_dir):
        path = start_dir
        visited = set()
        while path and path not in visited:
            visited.add(path)
            if any(cls.detect(path) for cls in PROVIDERS):
                return True
            parent = os.path.dirname(path)
            if parent == path:
                break
            path = parent
        return False
