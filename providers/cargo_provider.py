import os


class CargoProvider:
    name = 'cargo'

    @staticmethod
    def detect(path):
        return os.path.isfile(os.path.join(path, 'Cargo.toml'))

    def __init__(self, path):
        self.path = path

    def groups(self):
        cmds = ['cargo check', 'cargo build', 'cargo build --release']
        return [{
            'label': f'cargo  ({self.path})',
            'commands': cmds,
            'exec_map': {c: c for c in cmds},
            'cwd': self.path,
        }]
