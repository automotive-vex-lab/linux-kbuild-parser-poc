from .cve import (
    get_cve_index,
    cveRecord_cpes,
    cveRecord_affected_ranges,
    cve_is_published,
    version_test,
)
from . import vex
from .dotconfig import DotConfig

DEBUG = False
if DEBUG:
    import sys

def __to_obj_file(file: str):
    if file.endswith(('.c', '.s', '.S')):
        return file[:-2] + '.o'

    return file

def __file_to_configs(kbuild: dict, file: str):
    from pathlib import PosixPath

    configs = {}
    if not file.endswith('/'):
        objpath = __to_obj_file(file)
        config = kbuild.get(objpath) or []
        configs[objpath] = config

    while (file := str(PosixPath(file).parent) + '/') not in ('./', '/'):
        config = kbuild.get(file) or []
        configs[file] = config

    return configs

def __has_no_config(configs):
    for config in configs.values():
        if config:
            return False

    return True

def config_test(cveRecord: dict, kbuild: dict, dotconfig: dict) -> (bool, str):
    '''
    Returns: (bool, str)
    bool:
    - True : Affected
    - False : Not-Affected
    str : Basis for the test
    '''
    affected_ranges = cveRecord_affected_ranges(cveRecord)
    for range in affected_ranges:
        affected_files = range.get('programFiles') or []
        for file in affected_files:
            configs = __file_to_configs(kbuild, file)

            if __has_no_config(configs):
                return (True, f"Could not identify CONFIG in : {file}")

            if all((
                any((c in dotconfig.enabled for c in config)) for config in configs.values() if config
            )):
                _configs = set()
                for config in configs.values():
                    _configs |= set(config)

                return (True, f"configs {list(_configs)} in kernel")

    return (False, f"config not in kernel")

def __linux_in_cpes(cpes):
    '''
    Check for 'cpe:2.3:*:*:linux_kernel' or 'cpe:2.3:*:linux:linux'
    '''
    for cpe in cpes:
        if cpe.get('vendor') == 'linux' and cpe.get('product') == 'linux':
            return True
        if cpe.get('product') == 'linux_kernel':
            return True

    return False

def __load_json(path):
    import json

    with open(path) as f:
        data = json.load(f)

    return data

def __each_linux_cves(path: str):
    cve_index = get_cve_index(path)
    for cveId, path in cve_index.items():
        cveRecord = __load_json(path)

        cpes = cveRecord_cpes(cveRecord)

        if not cve_is_published(cveRecord):
            continue

        if not __linux_in_cpes(cpes):
            continue

        yield cveId, cveRecord

def scan_linux_vulns(path: str, kbuild: dict, dotconfig: dict, version: str = ''):
    timestamp = vex.timestamp()
    cpes = [
        # These CPE stands on Yocto style
        #f'cpe:2.3:*:linux:linux_kernel:{version}',
        #f'cpe:2.3:*:linux:linux:{version}',
        # These CPE for other tools
        f'cpe:2.3:*:linux:linux_kernel:{version}:*:*:*:*:*:*:*',
    ]

    statements = []
    for cveId, cveRecord in __each_linux_cves(path):
        if version and not version_test(cveRecord, version):
            continue

        ## Generate vex for affected CVE
        result, message = config_test(cveRecord, kbuild, dotconfig)
        if result:
            statement = vex.statement(
                    vulnerability = cveId,
                    products = cpes,
                    status = 'under_investigation',
                    impact_statement = message,
                    timestamp = timestamp,
            )
            if DEBUG:
                print(f'{cveId}: {message}', file=sys.stderr)
        else:
            statement = vex.statement(
                    vulnerability = cveId,
                    products = cpes,
                    status = 'not_affected',
                    justification = 'vulnerable_code_not_present',
                    impact_statement = 'Vulnerable code is excluded by CONFIG',
                    timestamp = timestamp,
            )
            if DEBUG:
                print(f'{cveId}: {message}', file=sys.stderr)

        statements.append(statement)

    vexDoc = vex.document(
            author = 'linux-vuln-scanner-tool',
            timestamp = timestamp,
            statements = statements,
    )

    return vexDoc

### CLI ###
def usage():
    import sys
    import os

    print(f'usage: {os.path.basename(sys.argv[0])} generate-vex --db-path <path> --kbuild <kbuild json path> --dotconfig <dotconfig path> --version <linux version>')
    print('')

def cli(argv: iter):
    import sys
    import json

    path = ''
    kbuild = ''
    dotconfig = ''
    version = ''
    while (arg := next(argv, None)):
        match arg:
            case '--db-path':
                path = next(argv, None)
            case '--kbuild':
                kbuild = next(argv, None)
            case '--dotconfig':
                dotconfig = next(argv, None)
            case '--version':
                version = next(argv, None)
            case '-h' | '--help':
                usage()
                sys.exit(0)
            case _:
                usage()
                sys.exit(1)

    if not all((path, kbuild, dotconfig)):
        usage()
        sys.exit(1)

    kbuild = __load_json(kbuild)

    try:
        dotconfig = DotConfig(**__load_json(dotconfig))
    except json.decoder.JSONDecodeError:
        with open(dotconfig) as f:
            dotconfig = DotConfig.parse_dotconfig(f)

    vexDoc = scan_linux_vulns(
            path = path,
            kbuild = kbuild,
            dotconfig = dotconfig,
            version = version,
    )

    print(json.dumps(vexDoc, indent=2))
