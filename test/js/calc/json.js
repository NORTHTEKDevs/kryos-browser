function p(x) { print(x) }
var o = JSON.parse('{"a":1,"b":[1.5,-0,1e3,"x\\n\\u0041",true,null],"c":{"2":1,"10":2,"z":3},"a":2}')
p(JSON.stringify(o))
p(JSON.stringify(o, null, 2))
p(JSON.stringify({d: new Date(0), u: undefined, f: function(){}, s: Symbol(), n: NaN, "k\u2028": "\ud800x\ud83d\ude00"}))
p(JSON.stringify([undefined, function(){}, -0, 1e21, 123456789, -5]))
p(JSON.stringify({a:{b:2,c:3},d:4}, ["a","b"]))
p(JSON.stringify({a:1,b:"s"}, function(k, v) { return typeof v === "number" ? v * 10 : v }, "\t"))
p(JSON.parse('{"a":[1,{"b":2}]}', function(k, v, c) { if (c && c.source) print(k + " src " + c.source); return v }) .a[1].b)
p(JSON.stringify([JSON.rawJSON("1e1000"), JSON.isRawJSON(JSON.rawJSON("1"))]))
var c = {a:[{}]}; c.a[0].back = c
try { JSON.stringify(c) } catch (e) { p(e.name + ": " + e.message) }
var bad = ['', '{', '[1,]', '{"a" 1}', 'tru', '"abc', '[1,2,3,4,5,6,7,8,9,10,11,12,13,x,15,16,17,18,19,20,21,22,23,24,25]', 'undefined', '01', '1.', '"\\x"', '{"a":1}x', '  \n  {\n "a": x}', '{"a":1,}', "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"]
for (var i = 0; i < bad.length; i++) { try { JSON.parse(bad[i]); p("no error " + bad[i]) } catch (e) { p(e.name + ": " + e.message) } }
