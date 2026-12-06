import json
import sys

data = json.load(sys.stdin)

_status = {}

for statement in data.get('statements') or []:
    vul_id = (statement.get('vulnerability') or {}).get('name')
    vul_status = statement.get('status')

    _status.setdefault(vul_status, []).append(vul_id)

for st, cves in _status.items():
    print(f'{st}: {len(cves)}', ','.join(cves))
