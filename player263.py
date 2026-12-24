"""A scripted 26.3 player (protocol 777, offline): joins, clicks the sign at 0 -60 3 and sends its text."""
import socket, struct, sys, time, uuid, zlib, hashlib
port=int(sys.argv[1]); NAME='Proof263'
def vi(n):
    n&=0xffffffff; o=b''
    while True:
        b=n&127; n>>=7; o+=bytes([b|(128 if n else 0)])
        if not n: return o
def pv(d,p=0):
    v=s=0
    while True:
        b=d[p]; p+=1; v|=(b&127)<<s; s+=7
        if not b&128: return p,v
st=lambda s: vi(len(s.encode()))+s.encode()
class C:
    def __init__(s): s.k=socket.create_connection(('127.0.0.1',port),10); s.b=b''; s.t=-1
    def rd(s,n):
        while len(s.b)<n:
            c=s.k.recv(65536)
            if not c: raise EOFError('the server closed the connection')
            s.b+=c
        o,s.b=s.b[:n],s.b[n:]; return o
    def send(s,i,p=b''):
        d=vi(i)+p
        if s.t>=0: d=vi(len(d))+zlib.compress(d) if len(d)>=s.t else vi(0)+d
        s.k.sendall(vi(len(d))+d)
    def recv(s):
        while True:  # take a packet off the buffer only when all of it is there
            n=sh=0; h=None
            for q,b in enumerate(s.b[:5]):
                n|=(b&127)<<sh; sh+=7
                if not b&128: h=q+1; break
            if h is not None and len(s.b)>=h+n: break
            c=s.k.recv(65536)
            if not c: raise EOFError('the server closed the connection')
            s.b+=c
        d=s.b[h:h+n]; s.b=s.b[h+n:]
        if s.t>=0:
            p,z=pv(d); d=zlib.decompress(d[p:]) if z else d[p:]
        p,i=pv(d); return i,d[p:]
def packs(d):
    try:
        p,k=pv(d); p,n=pv(d,p); return k>0 and d[p:p+n]==b'minecraft'
    except IndexError: return False
u=bytearray(hashlib.md5(('OfflinePlayer:'+NAME).encode()).digest()); u[6]=u[6]&15|48; u[8]=u[8]&63|128
log=lambda *a: print('26.3 player:',*a,flush=True)
c=C(); c.send(0,vi(777)+st('127.0.0.1')+struct.pack('>H',port)+vi(2)); c.send(0,st(NAME)+bytes(u))
while True:
    i,d=c.recv()
    if i==3: c.t=pv(d)[1]
    elif i==2: c.send(3); break
    elif i==0: log('login refused',d[:200]); sys.exit(1)
c.send(0,st('en_us')+b'\x04'+vi(0)+b'\x01\x7f'+vi(1)+b'\x00\x01'+vi(0))
while True:
    i,d=c.recv()
    if i==3: c.send(3); break
    if i==4: c.send(4,d)
    elif i==5: c.send(5,d)
    elif i==2: log('refused in configuration',d[:300]); sys.exit(1)
    elif packs(d): c.send(7,vi(0))
log('joined'); POS=struct.pack('>Q',(0<<38)|(3<<12)|(-60&0xfff)); t0=time.time(); done=opened=False; tsent=0
c.k.settimeout(.25); loaded=False
try:
    while time.time()-t0<14:
        try: i,d=c.recv()
        except (socket.timeout,TimeoutError): i=None
        if i==45: c.send(28,d)
        elif i==73:
            c.send(0,vi(pv(d)[1]))
            if not loaded: c.send(44); loaded=True
        elif i==11: c.send(11,struct.pack('>f',20.0))
        elif i==62: c.send(45,d)
        elif i==32: log('disconnected by the server:',d); sys.exit(0)
        elif i==61 and not opened:
            opened=True; log('the sign editor opened; sending the text')
            c.send(62,POS+st('Hello from')+st('Minecraft 26.3')+st('')+st('')+vi(1)); tsent=time.time()
        if time.time()-t0>6 and not done:
            done=True; log('clicking the sign'); c.send(66,vi(0)+POS+vi(2)+struct.pack('>fff',.5,.5,.45)+b'\x00\x00'+vi(1))
        if tsent and time.time()-tsent>4: log('still connected 4 seconds after sending the text'); break
    else: log('finished without the editor opening' if not opened else 'finished')
except (EOFError,ConnectionError) as e: log('DISCONNECTED:',e)
