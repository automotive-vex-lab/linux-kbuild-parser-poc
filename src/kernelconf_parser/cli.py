
def usage():
    import sys
    import os

    print(f'usage: {os.path.basename(sys.argv[0])} <option> <subcommand>')
    print('subcommands:')
    print('  kbuild')
    print('  dotconfig')
    print('  generate-vex')
    print('')
    print('options:')
    print(' -h, --help : Show this message.')

def cli():
    from .kbuild import cli as kbuild_cli
    from .dotconfig import cli as dotconfig_cli
    from .linux_vuln_scan import cli as linux_vuln_scan_cli
    import sys

    argv = sys.argv[1:]
    argv = iter(sys.argv[1:])
    if not argv:
        usage()
        sys.exit(1)

    while (arg := next(argv, None)):
        match arg:
            case '-h' | '--help':
                usage()
                sys.exit(0)
            case 'kbuild':
                kbuild_cli(argv)
                break
            case 'dotconfig':
                dotconfig_cli(argv)
                break
            case 'generate-vex':
                linux_vuln_scan_cli(argv)
                break
            case _:
                usage()
                sys.exit(1)
