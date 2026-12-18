import urllib.request, urllib.error, json

BASE = 'http://34.100.195.217:8083/graphql'

def gql(query):
    payload = json.dumps({'query': query}).encode()
    req = urllib.request.Request(BASE, data=payload, method='POST',
                                 headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.status, r.read().decode(errors='replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors='replace')
    except Exception as e:
        return None, str(e)

# Full introspection: all types + fields + args + descriptions
q = '''{
  __schema {
    queryType { fields { name description args { name description type { name kind ofType { name kind ofType { name kind } } } } type { name kind ofType { name kind } } } }
    mutationType { fields { name description args { name description type { name kind ofType { name kind ofType { name kind } } } } type { name kind ofType { name kind } } } }
    types {
      ... on __Type { name kind description fields { name description args { name type { name kind } } type { name kind } } inputFields { name description type { name kind } } }
    }
  }
}'''
s, b = gql(q)
print('status', s)
print(b[:8000])
print()
for name, query in [
    ('me', '{ me }'),
    ('companySecret', '{ companySecret }'),
    ('serverTime', '{ serverTime }'),
    ('systemVersion', '{ systemVersion }'),
    ('debugSqlQuery empty', '{ debugSqlQuery(query: "") }'),
    ('debugSqlQuery 1', '{ debugSqlQuery(query: "1") }'),
    ('adminPanelConfig no token', '{ adminPanelConfig(token: "") }'),
    ('listActiveSessions no filter', '{ listActiveSessions }'),
    ('internalLogViewer no args', '{ internalLogViewer }'),
]:
    s, b = gql(query)
    print(f'--- {name} [{s}] ---')
    print(b[:1500])
