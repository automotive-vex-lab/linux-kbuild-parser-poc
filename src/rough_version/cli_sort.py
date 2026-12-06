from rough_version import RoughVersion
import sys
import os

def usage():
    print('example:')
    print(f'  $ echo "2.3" "2.1" "1.0.rc-1" "1.0" | {os.path.basename(sys.argv[0])}')
    print('1.0.rc-1')
    print('1.0')
    print('2.1')
    print('2.3')
    print('')
    print('options:')
    print('  --desc : Show descending order')

def version_sort():
    argv = iter(sys.argv[1:])
    desc = False
    while (arg := next(argv, None)):
        match arg:
            case '--desc':
                desc = True

            case '-h' | '--help':
                usage()
                sys.exit(0)

    text = sys.stdin.read()
    versions = [str(n) for n in sorted(RoughVersion(line) for line in text.split())]
    if desc:
        versions = reversed(versions)
    print('\n'.join(versions))
