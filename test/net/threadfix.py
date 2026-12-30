# The compiler refuses module-level lists in code that runs on a spawned thread.
# Turns them into functions, in a build copy only.
import re, pathlib, sys
src = pathlib.Path(sys.argv[1])
c = (src / 'consts.kry').read_text(encoding='utf8')
names = re.findall(r'^let (\w+)(?:: \[i64\])? = \[', c, re.M)
if names:
    c = re.sub(r'^let (\w+)(?:: \[i64\])? = (\[.*\])[ \t]*$', r'fn \1() -> [i64] { return \2 }', c, flags=re.M)
    (src / 'consts.kry').write_text(c, encoding='utf8', newline='\n')
    for f in src.glob('*.kry'):
        if f.name == 'consts.kry': continue
        t = f.read_text(encoding='utf8')
        u = re.sub(r'\b(%s)\b' % '|'.join(names), r'\1()', t)
        if u != t: f.write_text(u, encoding='utf8', newline='\n')
