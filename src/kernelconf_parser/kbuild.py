import glob
import os
import sys
import re
import json

__ignored_path = {
    'include/',
}

def __arch_configs():
    return {
        'arch/alpha/': ['CONFIG_ALPHA'],
        'arch/arc/': ['CONFIG_ARC'],
        'arch/arm/': ['CONFIG_ARM'],
        'arch/arm26/': ['CONFIG_ARM26'],
        'arch/arm64/': ['CONFIG_ARM64'],
        'arch/avr32/': ['CONFIG_AVR32'],
        'arch/blackfin/': ['CONFIG_BLACKFIN'],
        'arch/cris/': ['CONFIG_CRIS'],
        'arch/csky/': ['CONFIG_CSKY'],
        'arch/c6x/': ['CONFIG_TMS320C6X'],
        'arch/frv/': ['CONFIG_FRV'],
        'arch/hexagon/': ['CONFIG_HEXAGON'],
        'arch/h8300/': ['CONFIG_H8300'],
        'arch/i386/': ['CONFIG_X86'],
        'arch/ia64/': ['CONFIG_IA64'],
        'arch/loongarch/': ['CONFIG_LOONGARCH'],
        'arch/metag/': ['CONFIG_METAG'],
        'arch/microblaze/': ['CONFIG_MICROBLAZE'],
        'arch/mips/': ['CONFIG_MIPS'],
        'arch/mn10300/': ['CONFIG_MN10300'],
        'arch/mips/': ['CONFIG_MIPS'],
        'arch/m32r/': ['CONFIG_M32R'],
        'arch/m68k/': ['CONFIG_M68K'],
        'arch/m68knommu/': ['CONFIG_M68KNOMMU'],
        'arch/nds32/': ['CONFIG_NDS32'],
        'arch/nios2/': ['CONFIG_NIOS2'],
        'arch/openrisc/': ['CONFIG_OPENRISC'],
        'arch/parisc/': ['CONFIG_PARISC'],
        'arch/ppc/': ['CONFIG_PPC', 'CONFIG_PPC32'],
        'arch/ppc64/': ['CONFIG_PPC', 'CONFIG_PPC64'],
        'arch/powerpc/': ['CONFIG_PPC', 'CONFIG_PPC32', 'CONFIG_PPC64'],
        'arch/riscv/': ['CONFIG_RISCV'],
        'arch/score/': ['CONFIG_SCORE'],
        'arch/s390/': ['CONFIG_S390'],
        'arch/sh/': ['CONFIG_SUPERH'],
        'arch/sh64/': ['CONFIG_SUPERH64'],
        'arch/sparc/': ['CONFIG_SPARC'],
        'arch/sparc64/': ['CONFIG_SPARC64'],
        'arch/tile/': ['CONFIG_TILE'],
        'arch/um/': ['CONFIG_UML'],
        'arch/unicore32/': ['CONFIG_UNICORE32'],
        'arch/v850/': ['CONFIG_V850'],
        'arch/xtensa/': ['CONFIG_XTENSA'],
        'arch/x86/': ['CONFIG_X86'],
        'arch/x86_64/': ['CONFIG_X86_64'],
    }

def is_ignored_path(name):
    for ignored in __ignored_path:
        if name in ignored:
            return True

    return False

def is_object_name(name):
    return name.endswith('.o')

def is_dir_name(name):
    return name.endswith('/')

def to_dir_name(name):
    return name + '/'

def to_real_path(name, srcdir='.'):
    return os.path.normpath(os.path.join(srcdir, name.replace('/', os.path.sep)))

def __parse_config(text):
    m = re.search('CONFIG_[A-Z0-9_]*', text)
    if m:
        return m.group()

    return ''

def __parse_variable(text):
    return re.findall(r'\$\(.*?\)', text)

def __include(text):
    m = re.search(r'^\s*include\s+', text)
    if m:
        return text[m.end():]

    return ''

def __handle_variable(makefile, var_define = None, srcdir='.'):
    path = to_real_path(makefile, srcdir)
    if not os.path.isfile(path):
        return []

    with open(path) as f:
        contents = f.read().strip().split('\n')

    to_be_replaced = set()

    dirname = os.path.dirname(path)

    if not var_define:
        var_define = {
            '$(src)': dirname,
            '$(srcdir)': srcdir,
            '$(srctree)': srcdir,
        }

    def scan(contents):
        new_contents = []
        rest_vars = set()
        var = value = None
        for line in contents:
            if '#' in line:
                line = line[:line.find('#')]

            if not line:
                var = value = None
                continue

            vars = __parse_variable(line)
            for v in vars:
                if '$(CONFIG_' in v:
                    continue

                val = var_define.get(v)
                if val:
                    line = line.replace(v, val)
                else:
                    rest_vars.add(v)

            new_contents.append(line)

            if var and line:
                var_define[var] += line
                if line[-1] != '\\':
                    var = value = None
                continue

            sub_make = __include(line)
            if sub_make:
                __handle_variable(sub_make, var_define)
                continue

            if var:
                value += line
                continue

            if '=' in line:
                try:
                    var, value = re.split('[+:]?=', line)
                except ValueError:
                    continue

                var = var.strip()
                value = value.strip()

            if var:
                if not re.match(r'^[_a-zA-Z]+[_a-zA-Z0-9]*$', var):
                    var = value = None
                    continue

                var = '$(' + var + ')'
                if var in value:
                    var = value = None
                    continue

                if '+=' in line and var in var_define:
                    var_define[var] += value
                else:
                    var_define[var] = value

                if value and value[-1] == '\\':
                    continue

                var = value = None

        return new_contents, rest_vars

    contents, rest_vars = scan(contents)

    while rest_vars:
        try:
            contents, new_rest_vars = scan(contents)
        except Exception as e:
            print(f'Error on {makefile}')
            raise e

        if rest_vars == new_rest_vars:
            break

        rest_vars = new_rest_vars

    return contents

def parse_kbuild(makefile, obj_dict = None, to_be_replaced = None, srcdir='.'):
    path = to_real_path(makefile, srcdir=srcdir)
    if not os.path.isfile(path):
        return {}

    if not obj_dict:
        obj_dict = {}

    if not to_be_replaced:
        to_be_replaced = {}

    dirname = os.path.dirname(path)
    contents = __handle_variable(makefile, srcdir=srcdir)

    target = None
    rest = None

    for line in contents:
        sub_make = __include(line)
        if sub_make:
            parse_kbuild(sub_make, obj_dict, to_be_replaced, srcdir=srcdir)

        if ':=' in line:
            target, rest = line.split(':=')
            target = target.strip()
            rest = rest.strip()
        elif '+=' in line:
            target, rest = line.split('+=', maxsplit=1)
            target = target.strip()
            rest = rest.strip()
        elif target:
            rest += line
        else:
            continue

        if rest.endswith('\\'):
            rest = rest[:-1]
            continue

        target_path = None
        if 'CONFIG_' not in target:
            if target.endswith('-objs'):
                obj = target.replace('-objs', '.o')
            elif target != 'obj-y' and target.endswith('-y'):
                obj = target.replace('-y', '.o')
            else:
                obj = target

            target_path = os.path.join(dirname, obj)
            config = obj_dict.get(target_path) or set([''])

            if not any(config):
                to_be_replaced.setdefault(target_path, [])

        else:
            config = set([__parse_config(target)])

        objs = rest.split()
        for obj in objs:
            if not is_dir_name(obj) and not is_object_name(obj):
                continue

            obj_path = os.path.join(dirname, obj)
            obj_path = os.path.normpath(obj_path)
            obj_path = obj_path.removeprefix(srcdir)
            obj_path = obj_path.removeprefix('/')
            if is_dir_name(obj):
                obj_path = to_dir_name(obj_path)

            if is_ignored_path(obj_path):
                continue

            for c in config:
                obj_dict.setdefault(obj_path, set()).add(c)

            if target_path and not any(config):
                to_be_replaced[target_path].append(obj_path)
            elif obj_path in to_be_replaced:
                for robj_path in to_be_replaced[obj_path]:
                    for c in config:
                        obj_dict.setdefault(robj_path, set()).add(c)

                del to_be_replaced[obj_path]

        target = rest = None

    for k, v in to_be_replaced.items():
        config = obj_dict.get(k) or set()
        if not any(config):
            continue

        for obj in v:
            for c in config:
                obj_dict.setdefault(obj, set()).add(c)

    return obj_dict

def __recurse_dirs(kbuild, visited_dirs=set(), srcdir='.'):
    ret = {}

    for k, v in kbuild.items():
        if k in visited_dirs:
            continue

        if is_dir_name(k):
            visited_dirs.add(k)

            path = to_real_path(k)
            kbuild_path = os.path.join(path, 'Kbuild')
            sub_kbuild = parse_kbuild(kbuild_path, srcdir=srcdir)
            sub_kbuild.update(__recurse_dirs(sub_kbuild, visited_dirs, srcdir=srcdir))
            ret.update(sub_kbuild)

            kbuild_path = os.path.join(path, 'Makefile')
            sub_makefile = parse_kbuild(kbuild_path, srcdir=srcdir)
            sub_makefile.update(__recurse_dirs(sub_makefile, visited_dirs, srcdir=srcdir))
            ret.update(sub_makefile)

    return ret

def parse_kbuild_recursive(linux_path):
    curdir = os.path.abspath(os.path.curdir)
    os.chdir(linux_path)

    kbuild = parse_kbuild('Kbuild')
    kbuild.update(parse_kbuild('Makefile'))
    kbuild.update(__recurse_dirs(kbuild))

    # for arch/
    for make_path in glob.glob(os.path.join('arch', '**', 'Makefile')):
        arch_make = parse_kbuild(make_path)
        kbuild.update(arch_make)
        kbuild.update(__recurse_dirs(arch_make))

    for kbuild_path in glob.glob(os.path.join('arch', '**', 'Kbuild')):
        arch_kbuild = parse_kbuild(kbuild_path)
        kbuild.update(arch_kbuild)
        kbuild.update(__recurse_dirs(arch_kbuild))
    os.chdir(curdir)

    kbuild.update(__arch_configs())

    return kbuild

def __shrink(kbuild):
    return {k: list(c for c in v if c) for k, v in kbuild.items() if any(v)}

def dump(srcdir):
    kbuild = __shrink(parse_kbuild_recursive(srcdir))
    print(json.dumps(kbuild, indent=2))

### CLI ###

def usage():
    import sys
    import os

    print(f'{os.path.basename(sys.argv[0])} kbuild [options] PATH')
    print('')
    print('Parse Kbuild/Makefile of linux kernel given PATH')

def cli(argv: iter):
    path = None

    while (arg := next(argv, None)):
        match arg:
            case '-h' | '--help':
                usage()
                sys.exit(0)
            case _:
                if path:
                    print('Multiple path specified', file=sys.stderr)
                    usage()
                    sys.exit(1)

                path = arg

    if not path:
        path = '.'

    dump(path)
