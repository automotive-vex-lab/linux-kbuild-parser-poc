import os
import glob
import json

def get_cve_index(path: str) -> list:
    published = glob.glob(os.path.join(path, 'cve', 'published', '**', 'CVE-*.json'), recursive=True)
    if not published:
        published = glob.glob(os.path.join(path, 'cves', '**', 'CVE-*.json'), recursive=True)

    return {cveId: path for path in published if (cveId := os.path.basename(path).removesuffix('.json'))}

def __fast_split_cpe23(cpe_string: str):
    if not cpe_string.startswith('cpe:2.3:'):
        raise TypeError(f'{cpe_string} is not cpe 2.3')

    nodes = cpe_string.removeprefix('cpe:2.3:').split(':')
    cpe_obj = dict(
        part = '',
        vendor = '',
        product = '',
        version = '',
        update = '',
        edition = '',
        language = '',
        sw_edition = '',
        target_sw = '',
        target_hw = '',
        other = '',
    )

    for value, key in zip(nodes, cpe_obj):
        cpe_obj[key] = value

    return cpe_obj

def cveRecord_cpes(cveRecord: dict) -> list[str]:
    '''
    Get CPEs in cveRecord
    '''
    cpeApplicability = ((cveRecord.get('containers') or {}).get('cna') or {}).get('cpeApplicability') or []
    cpes = []
    for obj in cpeApplicability:
        for node in obj.get('nodes') or []:
            for cpe in node.get('cpeMatch') or []:
                if not cpe.get('vulnerable'):
                    continue
                criteria = cpe.get('criteria') or ''
                try:
                    cpeObj = __fast_split_cpe23(criteria)
                except TypeError:
                    continue

                cpes.append(cpeObj)

    return cpes

def cve_is_published(cveRecord):
    state = (cveRecord.get('cveMetadata') or {}).get('state')
    return state == 'PUBLISHED'

def cveRecord_affected_ranges(cveRecord: dict):
    from rough_version import (
        RoughVersion,
        RangeElement, RangeAll, RangeNOT, RangeGE, RangeLT, RangeLE,
        RangeVector, RangeVectorAll, RangeVectorAny,
    )

    if not isinstance(cveRecord, dict):
        return {}

    cna_affected = ((cveRecord.get('containers') or {}).get('cna') or {}).get('affected') or []
    affected_ranges = []

    for verRange in cna_affected:
        defaultStatus = verRange.get('defaultStatus') or 'affected'
        if defaultStatus not in ('affected', 'unaffected'):
            # Unknows status
            continue

        versions = verRange.get('versions') or []
        unaffected_vector = []
        affected_vector = []
        for ver in versions:
            if 'git' == ver.get('versionType'):
                continue

            status = ver.get('status') or ''
            if not status:
                status = defaultStatus

            version = ver.get('version') or ''
            lessThan = ver.get('lessThan') or ''
            lessThanOrEqual = ver.get('lessThanOrEqual') or ''

            if lessThan:
                rangevector = RangeVectorAll([RangeGE(version), RangeLT(lessThan)])
            elif lessThanOrEqual:
                rangevector = RangeVectorAll([RangeGE(version), RangeLE(lessThanOrEqual)])
            else:
                rangevector = RangeElement(RoughVersion(version))

            if status == 'unaffected':
                unaffected_vector.append(rangevector)
            else:
                affected_vector.append(rangevector)

        if not affected_vector and not unaffected_vector:
            continue

        programFiles = verRange.get('programFiles') or []
        unaffected = RangeVectorAny(unaffected_vector)
        affected = RangeVectorAny(affected_vector)
        range = RangeVectorAny([RangeNOT(unaffected), affected])
        affected_ranges.append({
            'affected': range,
            'programFiles': programFiles,
        })

    return affected_ranges

def version_test(cveRecord: dict, version: str) -> bool:
    '''
    Returns:
    - True : Affected
    - False : Not-Affected
    '''
    affected_ranges = cveRecord_affected_ranges(cveRecord)
    for range in affected_ranges:
        if version in range.get('affected'):
            return True

    return False
