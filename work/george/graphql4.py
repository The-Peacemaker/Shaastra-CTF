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

def show(name, q):
    s, b = gql(q)
    print(f'--- {name} [{s}] ---')
    print(b[:1500])
    return b

show('me before', '{ me }')
# keep existing keys + debug_mode true
meta = '{"theme":"light","notifications":true,"debug_mode":true}'
show('updateMetadata debug_mode', 'mutation { updateMetadata(metadataJson: ' + json.dumps(meta) + ') { ok } }')
show('me after debug_mode', '{ me }')
show('promoteToManager', 'mutation { promoteToManager { newRole } }')
show('me after promote', '{ me }')
show('companySecret', '{ companySecret }')
