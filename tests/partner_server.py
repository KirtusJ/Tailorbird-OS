"""MCP servers of others, for programs/partners.txt. Written from the specification, revision 2026-07-28, and strict: whatever has to be in the head is
compared with the body, and a wrong request is refused as the specification says. Each path is another kind of server."""
import base64, http.server, json, re, time
V = '2026-07-28'; seen = []; M = 'io.modelcontextprotocol/'
S = lambda p, **k: {'type': 'object', 'properties': p, **k}
TOOLS = [
 {'name': 'tide', 'title': 'Tides', 'description': 'When the water is high\nat a place.', 'inputSchema': S({'place': {'type': 'string'}, 'days': {'type': 'integer'}}, required=['place'])},
 {'name': 'store', 'description': 'Keeps something', 'inputSchema': S({'region': {'type': 'string', 'x-mcp-header': 'Region'}, 'deep': S({'count': {'type': 'integer', 'x-mcp-header': 'Count'}, 'loud': {'type': 'boolean', 'x-mcp-header': 'Loud'}}), 'text': {'type': 'string', 'description': 'not "x-mcp-header": just words'}})},
 {'name': 'fails', 'description': 'Never works', 'inputSchema': {'type': 'object'}}, {'name': 'asks', 'description': 'Asks back', 'inputSchema': {'type': 'object'}}, {'name': 'shapes', 'description': 'Many kinds', 'inputSchema': {'type': 'object'}}, {'name': 'only.data', 'inputSchema': {'type': 'object'}},
 # described wrongly, each in its own way: these have to be left out
 {'name': 'bad_twice', 'inputSchema': S({'a': {'type': 'string', 'x-mcp-header': 'Same'}, 'b': {'type': 'string', 'x-mcp-header': 'SAME'}})}, {'name': 'bad_kind', 'inputSchema': S({'a': {'type': 'number', 'x-mcp-header': 'A'}})},
 {'name': 'bad_name', 'inputSchema': S({'a': {'type': 'string', 'x-mcp-header': 'A\r\nX-Evil: 1'}})}, {'name': 'bad_place', 'inputSchema': S({'a': {'type': 'array', 'items': {'type': 'string', 'x-mcp-header': 'A'}}})}, {'name': 'bad_empty', 'inputSchema': S({'a': {'type': 'string', 'x-mcp-header': ''}})}]
HEADED = {'store': {('region',): 'Region', ('deep', 'count'): 'Count', ('deep', 'loud'): 'Loud'}}
def plain(v): m = re.fullmatch(r'=\?base64\?(.*)\?=', v or ''); return base64.b64decode(m[1], validate=True).decode() if m else v
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(s, *a): pass
    def out(s, status, body=None, head={}, stream=None):
        s.send_response(status); b = b''
        if stream is not None:
            s.send_header('Content-Type', 'text/event-stream'); s.send_header('Transfer-Encoding', 'chunked'); s.end_headers()
            for x in stream:
                if isinstance(x, (int, float)): time.sleep(x); continue
                for i in range(0, len(x), 37): c = x[i:i + 37]; s.wfile.write(b'%x\r\n' % len(c) + c + b'\r\n'); s.wfile.flush()
            s.wfile.write(b'0\r\n\r\n'); return
        if body is not None: b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode(); s.send_header('Content-Type', 'application/json')
        [s.send_header(*x) for x in head.items()]; s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def no(s, status, i, code, text, data=None): s.out(status, {'jsonrpc': '2.0', 'id': i, 'error': {'code': code, 'message': text, **({'data': data} if data else {})}})
    def do_GET(s): s.out(405)
    def do_POST(s):
        raw = s.rfile.read(int(s.headers['Content-Length'])); q = json.loads(raw); k = s.path.strip('/'); i = q.get('id'); m = q['method']; p = q.get('params', {}); h = s.headers; seen.append((k, m, p, dict(h)))
        if set(re.split(r',\s*', h.get('Accept', ''))) < {'application/json', 'text/event-stream'}: return s.no(406, i, -32000, 'Accept')
        if k == 'key' and h.get('Authorization') != 'Bearer sesame-42': return s.out(401)
        if k == 'legacy': return s.legacy(q, m, i, h)
        if k == 'versions' and (h.get('MCP-Protocol-Version') == V): return s.no(400, i, -32022, 'Unsupported protocol version', {'supported': ['2025-11-25'], 'requested': V})
        if k == 'versions': return s.legacy(q, m, i, h)
        if k == 'future': return s.no(400, i, -32022, 'Unsupported protocol version', {'supported': ['2031-01-01'], 'requested': V})
        if k == 'silent': time.sleep(200); return
        if k == 'rubbish': return s.out(200, b'{"jsonrpc":"2.0","id":%d,"result":{"tools":[' % i)
        if k == 'huge': return s.out(200, b'{"jsonrpc":"2.0","id":%d,"result":{"tools":[],"x":"' % i + b'x' * 6000000 + b'"}}')
        # the rules of 2026-07-28
        meta = p.get('_meta', {}); why = None
        if h.get('MCP-Protocol-Version') != V or meta.get(M + 'protocolVersion') != V: why = 'version'
        elif h.get('Mcp-Method') != m: why = 'Mcp-Method'
        elif m == 'tools/call' and plain(h.get('Mcp-Name')) != p.get('name'): why = f"Mcp-Name {h.get('Mcp-Name')!r}"
        elif not isinstance(meta.get(M + 'clientInfo'), dict) or not isinstance(meta.get(M + 'clientCapabilities'), dict): why = '_meta'
        elif 'Mcp-Session-Id' in h: why = 'a session'
        if m == 'tools/call' and not why:
            for way, n in HEADED.get(p['name'], {}).items():
                v = p['arguments']
                for w in way: v = v.get(w) if isinstance(v, dict) else None
                g = plain(h.get('Mcp-Param-' + n)); want = None if v is None else json.dumps(v) if not isinstance(v, str) else v
                if g != want: why = f'Mcp-Param-{n}: {g!r} and not {want!r}'
        if why: return s.no(400, i, -32020, 'Header mismatch: ' + why)
        ok = lambda r: {'jsonrpc': '2.0', 'id': i, 'result': {'resultType': 'complete', **r}}
        if m == 'tools/list':
            if k != 'pages': return s.answer(k, ok({'tools': TOOLS, 'ttlMs': 1000, 'cacheScope': 'private'}))
            n = int(p.get('cursor', '0').split('"')[-1]); return s.out(200, ok({'tools': TOOLS[n:n + 2], **({'nextCursor': f'a"{n + 2}'} if n + 2 < 6 else {})}))
        if m != 'tools/call': return s.no(404, i, -32601, 'Method not found')
        a = p['arguments']; n = p['name']; t = lambda x: {'content': [{'type': 'text', 'text': x}]}
        if n == 'tide': return s.answer(k, ok(t(f"High at {a.get('place')} in {a.get('days', 1)} days: 14:05 ünd 02:31")))
        if n == 'store': return s.out(200, ok(t('kept')))
        if n == 'fails': return s.out(200, ok({**t('the harbour is closed'), 'isError': True}))
        if n == 'asks': return s.out(200, {'jsonrpc': '2.0', 'id': i, 'result': {'resultType': 'input_required', 'inputRequests': {}, 'requestState': 'x'}})
        if n == 'only.data': return s.out(200, ok({'content': [], 'structuredContent': {'depth': 4.5}}))
        if n == 'shapes': return s.out(200, ok({'content': [{'type': 'image', 'data': 'AAAA', 'mimeType': 'image/png'}, {'type': 'resource_link', 'uri': 'https://a.test/x', 'name': 'x'}, {'type': 'resource', 'resource': {'uri': 'y', 'text': 'inside'}}]}))
        s.no(200, i, -32602, 'Unknown tool: ' + n)
    def answer(s, k, r):
        if k != 'stream': return s.out(200, r)
        note = lambda m, **p: b'event: message\r\ndata: ' + json.dumps({'jsonrpc': '2.0', 'method': m, 'params': p}).encode() + b'\r\n\r\n'
        # reports on the way, a line that says nothing, an answer to somebody else, and then the line stays open for a long time
        s.out(200, stream=[b':\r\n\r\n', note('notifications/progress', progress=1), b'data: ' + json.dumps({**r, 'id': 99999}).encode() + b'\n\n', .3, b'data: ' + json.dumps(r).encode() + b'\n\n', 20, note('notifications/message', data='late')])
    def legacy(s, q, m, i, h):
        if m == 'initialize':
            if q['params'].get('protocolVersion') != '2025-11-25' or 'clientInfo' not in q['params'] or 'capabilities' not in q['params']: return s.no(400, i, -32602, 'initialize')
            return s.out(200, {'jsonrpc': '2.0', 'id': i, 'result': {'protocolVersion': '2025-11-25', 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'old', 'version': '1'}}}, {'Mcp-Session-Id': 'abc-123'})
        if h.get('Mcp-Session-Id') != 'abc-123': return s.no(400, None, -32000, 'Bad Request: Mcp-Session-Id header is required')
        if h.get('MCP-Protocol-Version') != '2025-11-25': return s.no(400, i, -32000, 'version')
        if m == 'notifications/initialized': return s.out(202) if i is None else s.no(400, i, -32600, 'no notification')
        if m == 'tools/list': return s.out(200, {'jsonrpc': '2.0', 'id': i, 'result': {'tools': TOOLS[:1]}})
        if m == 'tools/call': return s.out(200, {'jsonrpc': '2.0', 'id': i, 'result': {'content': [{'type': 'text', 'text': 'old but good: ' + json.dumps(q['params']['arguments'])}]}})
        s.no(200, i, -32601, 'Method not found')
