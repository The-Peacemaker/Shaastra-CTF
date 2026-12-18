import urllib.request, urllib.error, json, http.cookiejar

BASE = 'http://34.100.195.217:8083/graphql'
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def gql(query):
    payload = json.dumps({'query': query}).encode()
    req = urllib.request.Request(BASE, data=payload, method='POST',
                                 headers={'Content-Type': 'application/json'})
    try:
        with opener.open(req, timeout=8) as r:
            return r.status, r.read().decode(errors='replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors='replace')
    except Exception as e:
        return None, str(e)

def show(name, q):
    s, b = gql(q)
    print(f'--- {name} [{s}] ---')
    print(b[:1800])
    print('cookies:', [(c.name, c.value[:60]) for c in cj])
    return b

show('me (fresh cj)', '{ me }')
meta = '{"theme":"light","notifications":true,"debug_mode":true}'
show('updateMetadata', 'mutation { updateMetadata(metadataJson: ' + json.dumps(meta) + ') { ok } }')
show('me after', '{ me }')
show('promote', 'mutation { promoteToManager { newRole } }')
show('me final', '{ me }')
show('companySecret', '{ companySecret }')
