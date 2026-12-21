import json, secrets, time, socket, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
P=Path(__file__).parent
Q=json.loads((P/'questions.json').read_text()); rooms={}; lock=threading.RLock()
class H(BaseHTTPRequestHandler):
 def send(self,obj,status=200):
  b=json.dumps(obj).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(b)
 def do_GET(self):
  p=self.path.split('?')[0]; f={'/':'index.html','/picture.png':'picture.png'}.get(p)
  if not f: return self.send({},404)
  self.send_response(200); self.send_header('Content-Type','image/png' if f.endswith('png') else 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write((P/f).read_bytes())
 def do_POST(self):
  try:
   d=json.loads(self.rfile.read(int(self.headers['Content-Length']))); a=d['action']
   with lock:
    if a=='create':
     c=str(secrets.randbelow(900000)+100000)
     while c in rooms:c=str(secrets.randbelow(900000)+100000)
     t=secrets.token_urlsafe(24); rooms[c]={'host':t,'i':-1,'phase':'lobby','players':{},'votes':{},'start':0}; return self.send({'code':c,'token':t})
    r=rooms[d['code']]; t=d.get('token'); host=t==r['host']; ps=r['players']; i=r['i']; q=Q[i] if 0<=i<len(Q) else None
    if a=='join':
     assert r['phase']=='lobby' and len(ps)<10,'Lobby closed or full'; name=d['name'].strip()[:30]; assert name and name.lower() not in [p['name'].lower() for p in ps.values()],'Choose a unique name'; t=secrets.token_urlsafe(24); ps[t]={'name':name,'score':0}; return self.send({'token':t})
    assert host or t in ps,'Invalid session'
    if a=='next':
     assert host and r['phase'] in ('lobby','reveal'); r['i']+=1; r['votes']={}; r['start']=time.time(); r['phase']='question' if r['i']<len(Q) else 'done'
    if a=='reveal':
     assert host and r['phase']=='question'; r['phase']='reveal'
     if q['correct'] is not None:
      for k,(v,elapsed) in r['votes'].items():
       if v==q['correct']:ps[k]['score']+=1000+max(0,int(500*(1-elapsed/25)))
    if a=='answer':
     assert not host and r['phase']=='question' and t not in r['votes'] and time.time()-r['start']<=25,'Answer closed'; v=d['value']; assert isinstance(v,int) and 0<=v<(len(ps) if q['correct'] is None else len(q['options'])); r['votes'][t]=(v,time.time()-r['start'])
    i=r['i']; q=Q[i] if 0<=i<len(Q) else None; opts=([p['name'] for p in ps.values()] if q and q['correct'] is None else q['options'] if q else []); reveal=r['phase']=='reveal'; counts=[sum(v[0]==j for v in r['votes'].values()) for j in range(len(opts))] if reveal else []
    self.send({'phase':r['phase'],'i':i,'total':len(Q),'question':({k:v for k,v in q.items() if k!='correct'} if q else None),'options':opts,'correct':q['correct'] if q and reveal else None,'counts':counts,'players':sorted(ps.values(),key=lambda p:-p['score']),'answered':len(r['votes']),'locked':t in r['votes'],'remaining':max(0,25-int(time.time()-r['start']))})
  except Exception as e:self.send({'error':str(e) or 'Action unavailable'},400)
if __name__=='__main__':
 print('Open http://localhost:8765 on host. Players use your laptop LAN IP and port 8765.'); ThreadingHTTPServer(('0.0.0.0',8765),H).serve_forever()
