#!/usr/bin/env python3
"""The MCP server of the whole system, asked from outside: versions 2026-07-28 and 2025-11-25, what has to be refused, and each tool.
usage: mcp_.py IMAGE. The image has to be made from system.txt with tests/programs/mcp_door.txt as its first program: see image_with.sh"""
import http.client, json, re, socket, sys, time
from vm import VM, disk
PORT = 17332; bad = n = 0
v = VM(disk(sys.argv[1]), f' -netdev user,id=n0,hostfwd=tcp:127.0.0.1:{PORT}-:7332 -device virtio-net-pci,netdev=n0', name='mcp')
if not v.until('DOOR open', 120): sys.exit('the door did not open: ' + v.log()[-400:])
time.sleep(1); token = re.search(r'DOOR open\s+([0-9a-f]{48})', v.log())[1]
V = '2026-07-28'; META = {'io.modelcontextprotocol/protocolVersion': V, 'io.modelcontextprotocol/clientInfo': {'name': 'test', 'version': '1'}, 'io.modelcontextprotocol/clientCapabilities': {}}
def post(body, head, way='POST'):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=30); c.request(way, '/mcp', body, head); r = c.getresponse(); b = r.read(); c.close(); return r.status, b
def ask(method, params=None, meta=META, drop=(), legacy=False, raw=None, **head):
    p = dict(params or {}); h = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
    if legacy: h['MCP-Protocol-Version'] = '2025-11-25'
    else:
        p['_meta'] = meta; h |= {'MCP-Protocol-Version': V, 'Mcp-Method': method}
        if 'name' in p: h['Mcp-Name'] = p['name']
    h |= {k.replace('_', '-'): x for k, x in head.items()}; [h.pop(k, 0) for k in drop]
    s, b = post(raw if raw is not None else json.dumps({'jsonrpc': '2.0', 'id': 'q-1', 'method': method, 'params': p}), h); return s, json.loads(b) if b else None
def is_(what, ok, got=''):
    global bad, n; n += 1
    if not ok: bad += 1; print('WRONG:', what, str(got)[:300])
def tool(tool_, **a): s, r = ask('tools/call', {'name': tool_, 'arguments': a}); return r['result']['isError'], r['result']['content'][0]['text']
code = lambda r: r[1] and r[1].get('error', {}).get('code')
# who asks
is_('no token', ask('tools/list', drop=['Authorization'])[0] == 401); is_('a wrong token', ask('tools/list', Authorization='Bearer ' + '0' * 48)[0] == 401); is_('a token that is too short', ask('tools/list', Authorization='Bearer ' + token[:47])[0] == 401)
is_('a page of the web', ask('tools/list', Origin='http://evil.example')[0] == 403); is_('GET', post(None, {'Authorization': 'Bearer ' + token}, 'GET')[0] == 405)
# the new version
r = ask('server/discover'); is_('discover', r[0] == 200 and r[1]['id'] == 'q-1' and V in r[1]['result']['supportedVersions'] and r[1]['result']['resultType'] == 'complete' and 'tools' in r[1]['result']['capabilities'], r)
r = ask('tools/list'); T = r[1]['result']['tools']; is_('list', r[0] == 200 and len(T) == 7 and all(t['inputSchema']['type'] == 'object' for t in T) and r[1]['result']['resultType'] == 'complete' and r[1]['result']['ttlMs'] >= 0 and r[1]['result']['cacheScope'] == 'private', r)
r = ask('tools/list', MCP_Protocol_Version='2025-11-25', Mcp_Method='x'); is_('an older version in the head', r[0] == 200, r)
r = ask('tools/list', MCP_Protocol_Version='1900-01-01'); is_('unknown version', r[0] == 400 and code(r) == -32022 and V in r[1]['error']['data']['supported'] and r[1]['error']['data']['requested'] == '1900-01-01', r)
for what, r in {'other version in the body': ask('tools/list', meta=META | {'io.modelcontextprotocol/protocolVersion': '2025-11-25'}), 'no version in the body': ask('tools/list', meta={}), 'no version in the head': ask('tools/list', drop=['MCP-Protocol-Version']), 'other method in the head': ask('tools/list', Mcp_Method='tools/call'),
                'no method in the head': ask('tools/list', drop=['Mcp-Method']), 'other name in the head': ask('tools/call', {'name': 'write_shared', 'arguments': {}}, Mcp_Name='read_shared'), 'no name in the head': ask('tools/call', {'name': 'system_status'}, drop=['Mcp-Name'])}.items(): is_(what, r[0] == 400 and code(r) == -32020, r)
r = ask('tools/call', {'name': 'system_status'}, Mcp_Name='=?base64?c3lzdGVtX3N0YXR1cw==?='); is_('a name in Base64', r[0] == 200 and 'Tailorbird OS' in r[1]['result']['content'][0]['text'], r)
r = ask('nothing/here'); is_('unknown method', r[0] == 404 and code(r) == -32601, r); r = ask('initialize', drop=['MCP-Protocol-Version', 'Mcp-Method']); is_('initialize', r[1]['result']['protocolVersion'] == '2025-11-25', r)
r = ask('tools/call', {'name': 'rm'}); is_('unknown tool', code(r) == -32602, r)
for raw in ('', '{', '[]', '{"jsonrpc":"2.0","id":1,"method":"tools/list"} x', '{"jsonrpc":"1.0","id":1,"method":"x"}', '[{"jsonrpc":"2.0","id":1,"method":"tools/list"}]', '{"jsonrpc":"2.0","id":{},"method":"x"}', '[' * 5000, '"' + 'x' * 100000): r = ask('x', raw=raw); is_('damaged: ' + raw[:30], r[0] == 400 and code(r) in (-32700, -32600), r)
for k in ('99999999999999999999', '9223372036854775808', '-1', '0x10'):
    # without a token: nobody may end the door by that, and it does not start again for ever
    c = socket.create_connection(('127.0.0.1', PORT), timeout=8); c.sendall(f'POST /mcp HTTP/1.1\r\nContent-Length: {k}\r\n\r\n'.encode())
    try: b = c.recv(99)
    except ConnectionResetError: b = b''
    c.close(); is_('length ' + k, not b.startswith(b'HTTP/1.1 2'), b)
time.sleep(1); is_('the door is still there', ask('server/discover')[0] == 200 and 'mcp stopped' not in v.log())
is_('a notice', ask('x', raw='{"jsonrpc":"2.0","method":"notifications/x"}')[0] == 202)
# the older version
r = ask('tools/list', legacy=True); is_('older: list', r[0] == 200 and 'resultType' not in r[1]['result'], r); r = ask('ping', legacy=True); is_('older: ping', r[1]['result'] == {}, r); r = ask('ping'); is_('new: no ping', r[0] == 404, r)
# the tools
time.sleep(11); hello = 'fn main() { put("hi") return 0 }'
is_('page', 'line_text' in tool('language_page')[1] and 'step(g, EVER)' in tool('language_page')[1]); is_('good program', tool('check_program', program=hello)[0] is False, tool('check_program', program=hello)); r = tool('check_program', program='fn main() {\n x = y\n}'); is_('bad program', r[0] and r[1].startswith('line 2'), r)
is_('write', tool('write_shared', name='a b.txt', text='häh? "\\\n😀')[0] is False); is_('read', tool('read_shared', name='a b.txt') == (False, 'häh? "\\\n😀')); is_('list', 'a b.txt' in tool('list_shared')[1])
for f in ('../notes/private.txt', '/notes/private.txt', '..', '.', '', 'x/y', 'x' * 61, 'x\n', '\x00'): r = tool('read_shared', name=f); is_('name ' + repr(f), r[0] and 'nobody outside' not in r[1], r); r = tool('write_shared', name=f, text='x'); is_('write to ' + repr(f), r[0], r)
r = ask('tools/call', {'name': 'read_shared', 'arguments': {'name': 5}}); is_('a number as name', r[1]['result']['isError'], r); time.sleep(11)
r = [tool('system_status')[0] for _ in range(60)]; is_('too many calls', True in r and False in r and r.index(True) >= 35, r); time.sleep(11)
# a proposal
P = open(sys.path[0] + '/answers/good.txt').read().split('```humboldt\n')[1].split('```')[0]
r = tool('propose_application', title='Water today', about='Counts glasses.', program=P); is_('proposal', not r[0] and 'stall' in r[1], r); r2 = tool('propose_application', title='Second', about='x', program=P); is_('only one at a time', r2[0], r2)
time.sleep(8); v.picture().save('/tmp/shots/mcp.png')
print(f'{n} questions, {bad} answered wrong'); sys.exit(bad > 0)
