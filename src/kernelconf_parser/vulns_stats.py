if __name__ == '__main__':
    import json
    import glob
    import sys
    import os

    def usage():
        print(f'usage: {sys.argv[0]} [OPTIONS] PATH')
        print('')
        print('Show vulns statistics from PATH') 
        print('')
        print('OPTIONS:')
        print('  -h, --help :  Show this message.')

    argv = iter(sys.argv[1:])
    path = ''
    while (arg := next(argv, None)):
        match arg:
            case '-h' | '--help':
                usage()
                sys.exit(0)
            case _:
                if not path:
                    path = arg

        arg = next(argv, None)

    if not path or not os.path.isdir(path):
        usage()
        sys.exit(1)

    published = glob.glob(os.path.join(path, 'cve', 'published', '**', 'CVE-*.json'), recursive=True)
    if not published:
        published = glob.glob(os.path.join(path, 'cves', '**', 'CVE-*.json'), recursive=True)

    affected_files_count = {}
    files_per_cve = {}
    affected_files_stats = {}

    for cve_path in published:
        with open(cve_path) as f:
            cve_data = json.load(f)

        cve_id = (cve_data.get('cveMetadata') or {}).get('cveId') or 'UNKNOWN-CVE'

        affected = ((cve_data.get('containers') or {}).get('cna') or {}).get('affected') or []
        affected_files = set()
        for p in affected:
            for f in p.get('programFiles') or []:
                affected_files.add(f)

        files_count = len(affected_files)
        affected_files_count[files_count] = affected_files_count.setdefault(files_count, 0) + 1

        files_per_cve.setdefault(files_count, []).append(cve_id)

        for f in affected_files:
            affected_files_stats[f] = affected_files_stats.setdefault(f, 0) + 1

    stats = {
        'affected_files_count': affected_files_count,
        'files_per_cve': files_per_cve,
        'affected_files_stats': affected_files_stats,
    }

    json.dump(stats, open('cve_stats.json', 'w'), indent=2)

    print('All CVEs:', sum(affected_files_stats.values()))
    print('Files count:', len(affected_files_stats))
    print('Top 50 affected files in CVEs:')
    for f in reversed(sorted(affected_files_stats, key=lambda f: affected_files_stats[f])[-50:]):
        print(f'{f}\t{affected_files_stats[f]}')
