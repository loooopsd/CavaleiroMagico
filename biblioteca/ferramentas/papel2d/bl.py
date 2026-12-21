"""Cliente do complemento MCP (Blender Lab) no Blender aberto do usuario. Uso: python bl.py arquivo.py [timeout]  |  echo codigo | python bl.py - [timeout]"""
import sys,json,socket,time
sys.stdout.reconfigure(encoding="utf-8")
def run(code,timeout=600,port=9877):
    s=socket.create_connection(('127.0.0.1',port),timeout=10);s.settimeout(timeout)
    s.sendall((json.dumps({"type":"execute","code":code,"strict_json":False})+"\0").encode('utf-8'))
    b=bytearray()
    while True:
        d=s.recv(65536)
        if not d:break
        b+=d
        if b.endswith(b"\0"):break
    s.close()
    return json.loads(b.rstrip(b"\0").decode('utf-8')) if b else {"status":"vazio"}
if __name__=='__main__':
    src=sys.stdin.read() if sys.argv[1]=='-' else open(sys.argv[1],encoding='utf-8').read()
    to=float(sys.argv[2]) if len(sys.argv)>2 else 600
    t=time.time();r=run(src,to)
    if r.get('stdout'):print(r['stdout'][-6000:])
    if r.get('stderr'):print('STDERR',r['stderr'][-2500:])
    if r.get('status')!='ok':print(r.get('status'),r.get('message','')[-4000:])
    else:print(json.dumps(r.get('result'),ensure_ascii=False)[:9000])
    print(f'({time.time()-t:.1f}s)')
