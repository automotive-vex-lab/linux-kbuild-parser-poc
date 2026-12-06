import sys

def __id(context: dict):
    import json
    import hashlib

    text = json.dumps(context)
    doc_hash = hashlib.sha256(text.encode('utf-8'))
    return doc_hash.hexdigest()

def timestamp():
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    return now.isoformat().replace('+00:00', 'Z')

def document(
    id: str = '',
    author: str = '', 
    role: str = '',
    version: int = 1,
    timestamp: str = '',
    statements: list[dict] = list(),
):

    context = 'https://openvex.dev/ns/v0.2.0'

    if not timestamp:
        timestamp = timestamp()

    if id and isinstance(id, str):
        if len(id) > 100:
            id = id[:99]
    else:
        id = __id(dict(
            context = context,
            author = author, 
            role = role,
            version = version,
            statements = statements,
            timestamp = timestamp
        ))

    doc = {
        '@context': context,
        '@id': f'https://github.com/automotive-vex-lab/vex-{id}',
        'author': author,
        'version': version,
        'statements': statements,
        'timestamp': timestamp,
    }

    if role:
        doc['role'] = role

    return doc

def _purl(purl_text):
    return {'purl': purl_text}

def _cpe22(cpe22_text):
    return {'cpe22': cpe22_text}

def _cpe23(cpe23_text):
    return {'cpe23': cpe23_text}

def product_identifiers(text: str):
    product = {}
    ids = {}
    if text.startswith('pkg:'):
        product['@id'] = text
        ids.update(_purl(text))
    elif text.startswith('cpe:2.3:'):
        ids.update(_cpe23(text))
    elif text.startswith('cpe:/'):
        ids.update(_cpe22(text))

    if ids:
        product['identifiers'] = ids

    return product

def statement(
        vulnerability: str,
        products: list[str] | dict,
        status: str,
        version: int = 0,
        timestamp: str = '',
        supplier: str = '',
        status_notes: str = '',
        justification: str = '',
        impact_statement: str = '',
        action_statement: str = '',
        action_statement_timestamp: str ='',
):
    if not timestamp:
        timestamp = timestamp()

    if status == 'not_affected' and not any((justification, impact_statement)):
        print(f'WARN: {vulnerability}: status is "not_affected" but justification or impact_statement are not set', file=sys.stderr)

    if isinstance(products, list):
        products = [product_identifiers(p) for p in products]

    s = {
        'vulnerability': {
            'name': vulnerability,
        },
        'products': products,
        'status': status,
        'timestamp': timestamp,
    }

    if version:
        s['version'] = version

    if supplier:
        s['supplier'] = supplier

    if status_notes:
        s['status_notes'] = status_notes

    if justification:
        s['justification'] = justification

    if impact_statement:
        s['impact_statement'] = impact_statement

    if action_statement:
        s['action_statement'] = action_statement

    if action_statement_timestamp:
        s['action_statement_timestamp'] = action_statement_timestamp

    return s
