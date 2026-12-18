import urllib.request, urllib.error, json

BASE = 'http://34.100.195.217:8083'

def gql(query, variables=None):
    payload = json.dumps({'query': query, 'variables': variables or {}}).encode()
    req = urllib.request.Request(BASE + '/graphql', data=payload, method='POST',
                                 headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.status, r.read().decode(errors='replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors='replace')
    except Exception as e:
        return None, str(e)

tests = [
 ('introspection types', '{ __schema { types { name kind } } }'),
 ('introspection queryType', '{ __schema { queryType { fields { name args { name type { name kind ofType { name kind } } } type { name kind } } } mutationType { fields { name } } } }'),
 ('simple __typename', '{ __typename }'),
 ('empty', ''),
]
for name, q in tests:
    s, b = gql(q)
    print(f'--- {name} status={s} ---')
    print(b[:3000])
    print()
