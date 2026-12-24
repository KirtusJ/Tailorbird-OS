#!/usr/bin/env python3
"""A stand-in for a model, for tests: it speaks the streaming chat interfaces of both kinds (/v1/chat/completions and /v1/messages) and answers
from files. model_server.py PORT FILE...: the first question gets the first file, and so on; the last one again and again. FILE may be
`=error`, `=cut` (the connection ends in the middle), or `=slow` (letters come slowly, without end). It writes each question to OUT/asked-N.json."""
import http.server, json, os, sys, time
OUT = os.environ.get('OUT', '/tmp') + '/'; files = sys.argv[2:]; n = 0; asked = []      # talk.py puts answers into `files` itself: text with a line end in it
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(s, *a): pass
    def do_POST(s):
        global n
        body = s.rfile.read(int(s.headers['Content-Length'])); f = files[min(n, len(files) - 1)]; n += 1
        asked.append((s.path, dict(s.headers), json.loads(body)))
        json.dump({'path': s.path, 'headers': dict(s.headers), 'body': json.loads(body)}, open(f'{OUT}asked-{n}.json', 'w'), indent=1)
        if f == '=error':
            b = json.dumps({'error': {'type': 'overloaded', 'message': 'not today "quoted" \u00fc'}}).encode(); s.send_response(529); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b); return
        t = f if '\n' in f else open(f).read() if f[0] != '=' else 'TITLE: Slow\nABOUT: x\n```humboldt\n' + '# and on it goes\n' * 100000
        s.send_response(200); s.send_header('Content-Type', 'text/event-stream'); s.send_header('Transfer-Encoding', 'chunked'); s.end_headers()
        ant = s.path.endswith('/messages')
        def put(d, ev=None):
            b = ((f'event: {ev}\n' if ev else '') + 'data: ' + (d if isinstance(d, str) else json.dumps(d)) + '\n\n').encode()
            for i in range(0, len(b), 1400): p = b[i:i + 1400]; s.wfile.write(b'%x\r\n%s\r\n' % (len(p), p))
            s.wfile.flush()
        try:
            if ant: put({'type': 'message_start', 'message': {'usage': {'input_tokens': 321}}}, 'message_start'); put({'type': 'content_block_start', 'index': 0}, 'content_block_start')
            step = 23
            for i in range(0, len(t), step):
                p = t[i:i + step]
                put({'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': p}} if ant else {'choices': [{'index': 0, 'delta': {'content': p}, 'finish_reason': None}]}, ant and 'content_block_delta')
                if f == '=slow': time.sleep(.02)
                if f == '=cut' and i > 300: s.connection.close(); return
            if ant: put({'type': 'message_delta', 'delta': {'stop_reason': 'end_turn'}, 'usage': {'output_tokens': len(t) // 4}}, 'message_delta'); put({'type': 'message_stop'}, 'message_stop')
            else: put({'choices': [{'index': 0, 'delta': {}, 'finish_reason': 'stop'}]}); put({'choices': [], 'usage': {'prompt_tokens': 321, 'completion_tokens': len(t) // 4}}); put('[DONE]')
            s.wfile.write(b'0\r\n\r\n'); s.wfile.flush()
        except OSError: pass
        s.close_connection = True
if __name__ == '__main__': http.server.ThreadingHTTPServer(('0.0.0.0', int(sys.argv[1])), H).serve_forever()
