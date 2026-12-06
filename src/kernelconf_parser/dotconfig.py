
from dataclasses import dataclass, field, asdict
import json

@dataclass
class DotConfig:
    enabled: list[str] = field(default_factory=list)
    disabled: list[str] = field(default_factory=list)

    @classmethod
    def parse_dotconfig(cls, stream):
        import re

        enabled_config = set()
        disabled_config = set()

        for ln, line in enumerate(stream.readlines()):
            line = line.strip()

            if not line:
                continue

            match = re.search(r'CONFIG_[0-9A-Z_]*', line)
            if not match:
                continue

            config = match.group()

            if line.startswith('#'):
                disabled_config.add(config)
            else:
                try:
                    _, value = line.split('=', maxsplit = 1)
                    value = value.strip().strip('"')
                except ValueError:
                    print('ERROR on', line, f'(line number {ln})')
                    continue

                if value != 'n':
                    enabled_config.add(config)
                else:
                    disabled_config.add(config)

        return cls(
            enabled = sorted(enabled_config),
            disabled = sorted(disabled_config),
        )

    @classmethod
    def parse_spdx(cls, stream):
        data = json.load(stream)

        enabled_config = set()
        build_nodes = [node for node in data.get('@graph') or [] if node.get('type') == 'build_Build']
        for node in build_nodes:
            enabled_config |= set(p for p in node.get('build_parameter') or [] if p.get('type') == 'DictionaryEntry' and (p.get('key', '') or '').startswith('CONFIG_'))

        return cls(
            enabled = sorted(enabled_config),
        )

### CLI ###
def usage():
    import sys
    import os

    print(f'Usage: {os.path.basename(sys.argv[0])} dotconfig PATH')
    print('')
    print('Dump .config of PATH')

def cli(argv: iter):
    import sys
    import os

    path = ''
    while (arg := next(argv, None)):
        match arg:
            case '-h' | '--help':
                usage()
                sys.exit(0)
            case _:
                path = arg
                break

    if not path or not os.path.isfile(path):
        print(f'Error: {path} cannot open', file=sys.stderr)
        usage()
        sys.exit(1)

    with open(path) as f:
        dotconfig = DotConfig.parse_dotconfig(f)

    print(json.dumps(asdict(dotconfig), indent=2))
