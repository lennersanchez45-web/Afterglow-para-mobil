import sys,json
for l in sys.stdin:
    r=json.loads(l)
    if r['name'] in('done','open'):continue
    if 'fps' not in r:print(r['name'],{k:v for k,v in r.items() if k not in('tag','at','name')});continue
    print(f"{r['name']:7} {r['canvas'][0]}x{r['canvas'][1]} fps {r['fps']:5} frame {r['frame']} late {r['late']}% (by the browser's clock {r.get('rlate')}%, {r['raf']}) cpu {r['cpu']} gpu {r['gpu']} sharp {r['scale']} {'' if r['focus'] else 'NO FOCUS'}",*r['errs'])
    if len(r.get('steps',[]))>0:print('    ',' | '.join(f'{k:.2f}: {n} frames, chip {a}/{b} ms, {l} late' for k,n,a,b,l in r['steps']))
    if r.get('trace'):print('     chip',*[round(x,1) for x in r['trace'][0]]);print('     gap ',*r['trace'][1]);print('     raf ',*r['trace'][2])
    if r.get('dips'):print('     late frames [second, gap, script ms, chip ms, sharpness, drifting, km/h, area]:',*r['dips'])
    if r.get('stats'):print('   ',r['stats'].replace('\n','\n    ')[:1500])
