# All wrong answers of a case, not only the first: diffcase.py NAME exe
import sys,subprocess,re,os
name,exe=sys.argv[1:3]
src=open(f'test/browser/cases/{name}.txt',encoding='utf8').read().split('\n')
steps=[l for l in src if not l.startswith('=') and not l.startswith('#')]
want=[l[2:] if l.startswith('= ') else '' for l in src if l.startswith('=')]
open('test/browser/dbg4.txt','w',encoding='utf8',newline='\n').write('\n'.join(steps)+'\n')
r=subprocess.run(['sh','tools/try.sh','dbg4',exe],capture_output=True,env={**os.environ,'KB_LIMIT':'60'}).stdout.decode('utf8','replace').replace('\r','').split('\n')
import difflib
for l in difflib.unified_diff(want,r,'edge','ours',lineterm='',n=0):
    if not l.startswith('@@'): print(l[:4000])
