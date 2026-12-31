// Parses HTTP messages with llhttp.wasm. BYTES is the module; out prints a line.
var x, seen;
var text = (at, n) => String.fromCharCode.apply(null, new Uint8Array(x.memory.buffer, at, n));
var part = name => (p, at, n) => { seen.push(name + '=' + text(at, n)); return 0; };
var env = { wasm_on_url: part('url'), wasm_on_status: part('status'), wasm_on_header_field: part('field'), wasm_on_header_value: part('value'),
  wasm_on_body: (p, at, n) => { seen.push('body=' + text(at, n)); return 0; }, wasm_on_message_begin: () => { seen.push('begin'); return 0; },
  wasm_on_headers_complete: () => { seen.push('headers'); return 0; }, wasm_on_message_complete: () => { seen.push('complete'); return 0; } };
x = new WebAssembly.Instance(new WebAssembly.Module(BYTES), { env: env }).exports;
x._initialize();
function parse(message, type, chunk) {
  seen = [];
  var parser = x.llhttp_alloc(type), buf = x.malloc(message.length), k = 0, err = 0;
  var bytes = new Uint8Array(x.memory.buffer, buf, message.length);
  for (var i = 0; i < message.length; i++) bytes[i] = message.charCodeAt(i);
  while (k < message.length && !err) { var n = Math.min(chunk, message.length - k); err = x.llhttp_execute(parser, buf + k, n); k += n; }
  var r = [err, x.llhttp_get_status_code(parser), x.llhttp_get_method(parser), x.llhttp_get_http_minor(parser), x.llhttp_should_keep_alive(parser)].join(' ');
  x.llhttp_free(parser); x.free(buf);
  return r + ' ' + seen.join('|');
}
out(parse('HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 5\r\n\r\nhello', 2, 1000));
out(parse('HTTP/1.1 404 Not Found\r\nTransfer-Encoding: chunked\r\n\r\n4\r\nwasm\r\n3\r\nrun\r\n0\r\n\r\n', 2, 7));
out(parse('POST /a/b?c=1 HTTP/1.0\r\nHost: example.org\r\nContent-Length: 2\r\n\r\nhi', 1, 3));
out(parse('GET / HTTP/9\r\nbad header\r\n\r\n', 1, 1000));
var t0 = Date.now(), last;
for (var j = 0; j < 2000; j++) last = parse('GET /i?' + (j % 10) + ' HTTP/1.1\r\nHost: a\r\nAccept: */*\r\nUser-Agent: test\r\n\r\n', 1, 1000);
out(last);
