import glob
import json
import os
from rough_version import RoughVersion

def _normalized_dict(d):
    return {
        k: list(v) for k, v in d.items()
    }

def _parsed_kbuilds(files):
    for v in sorted((
            (path, RoughVersion(os.path.basename(path).removesuffix('.json')))
                for path in files
    ), key=lambda n: n[1]):
        yield v[0]

aliases = {}
configs = {}
files = glob.glob('parsed_kbuild/**/*.json', recursive=True)
num = len(files)

## Re-struct parsed kbuild
for i, path in enumerate(_parsed_kbuilds(files), start=1):
    message = f'\r[{i}/{num}]: {path}'
    print(message, end="", flush=True)
    kbuild = json.load(open(path))

    for k, v in kbuild.items():
        for config in v:
            aliases.setdefault(k, set()).add(config)
            configs.setdefault(config, set()).add(k)
    print(' ' * len(message), end="", flush=True)
print('')

aliases = _normalized_dict(aliases)
configs = _normalized_dict(configs)

with open('kbuild.json', 'w') as f:
    json.dump(aliases, f, indent=2)
    print('write to kbuild.json')

with open('configs.json', 'w') as f:
    json.dump(configs, f, indent=2)
    print('write to configs.json')
