"""Execute production C headers on Windows x64, without Visual Studio/CRT.
Only sqrtf/acosf are bridged to Python's math library. GPIO is not emulated.
MPU9250 register transport is a fake with recorded requests and injected failures.
"""
from pathlib import Path
import ctypes as C, math, os, subprocess, json
root=Path(__file__).resolve().parents[1]
os.chdir(root);out=root/'checks';out.mkdir(exist_ok=True)
clang=os.environ.get('HOST_CLANG',str(root.parent/'tools/sc-dt/llvm/bin/clang.exe'))
exports=['set_math','filter_update','sensor_init','sensor_read','decode_signed','sequence_begin','sequence_step']
subprocess.run([clang,'--target=x86_64-pc-windows-msvc','-fuse-ld=lld','-nostdlib','-O0',
               '-Wall','-Wextra','-Werror','-Isrc','-Itests/host_include','tests/host_bridge.c',
               '-Wl,/dll,/noentry,'+','.join('/export:'+x for x in exports),
               '-o','checks/host_bridge.dll'],check=True)
lib=C.CDLL(str(out/'host_bridge.dll'))
F=C.c_float; U=C.c_uint; B=C.c_uint8; P=C.POINTER
Unary=C.CFUNCTYPE(F,F)
sqrt_cb=Unary(math.sqrt);acos_cb=Unary(math.acos)
lib.set_math.argtypes=[Unary,Unary];lib.set_math(sqrt_cb,acos_cb)
class Filter(C.Structure):_fields_=[('x',F),('y',F),('z',F),('ready',C.c_int)]
lib.filter_update.argtypes=[P(Filter),F,F,F,F,P(F)];lib.filter_update.restype=C.c_int
results=[]
def check(name,value):
    if not value:raise AssertionError(name)
    results.append('PASS '+name)
for deg in (0,30,45,60,90,120,180):
    s=Filter();a=F();r=math.radians(deg)
    ok=lib.filter_update(C.byref(s),math.sin(r),0,math.cos(r),.1,C.byref(a))
    check('C static angle '+str(deg),ok and abs(a.value-deg)<.02)
for name,vec,alpha in [('zero',[0,0,0],.1),('nan',[float('nan'),0,1],.1),
                       ('inf',[float('inf'),0,1],.1),('alpha zero',[0,0,1],0),
                       ('alpha negative',[0,0,1],-.1),('alpha >1',[0,0,1],1.1),
                       ('alpha nan',[0,0,1],float('nan'))]:
    s=Filter();a=F(-123)
    check('C reject '+name,not lib.filter_update(C.byref(s),*vec,alpha,C.byref(a)) and not s.ready and a.value==-123)
s=Filter();a=F()
lib.filter_update(C.byref(s),0,0,1,.1,C.byref(a))
lib.filter_update(C.byref(s),1,0,0,.1,C.byref(a))
check('C EMA one-step response',abs(s.x-.1)<1e-6 and abs(s.z-.9)<1e-6 and abs(a.value-math.degrees(math.atan(1/9)))<.001)
lib.filter_update(C.byref(s),1,0,0,1,C.byref(a))
check('C alpha=1 no smoothing',abs(a.value-90)<.001)
Read=C.CFUNCTYPE(C.c_int,B,P(B),U);Write=C.CFUNCTYPE(C.c_int,B,B);Sleep=C.CFUNCTYPE(None,C.c_uint32)
class Bus(C.Structure):_fields_=[('read',Read),('write',Write),('sleep',Sleep)]
lib.sensor_init.argtypes=[P(Bus)];lib.sensor_read.argtypes=[P(Bus),P(F)]
events=[];fail_at=-1;calls=0;identity=0x71
raw=[0x40,0,0xc0,0,0x20,0]
def read(reg,buf,n):
    global calls
    calls+=1;events.append(['read',reg,n])
    if calls==fail_at:return 0
    values=[identity] if reg==0x75 and n==1 else raw if reg==0x3b and n==6 else []
    if len(values)!=n:return 0
    for i,v in enumerate(values):buf[i]=v
    return 1
def write(reg,value):
    global calls
    calls+=1;events.append(['write',reg,value]);return int(calls!=fail_at)
def sleep(ms):events.append(['sleep',ms])
rc,wc,sc=Read(read),Write(write),Sleep(sleep);bus=Bus(rc,wc,sc)
expected=[['read',0x75,1],['write',0x6b,0x80],['sleep',100],['write',0x6b,1],
          ['write',0x6c,0],['sleep',20],['write',0x1b,0],['write',0x1c,0],
          ['write',0x1d,3],['write',0x1a,3],['write',0x19,9]]
check('C MPU initialization register order',lib.sensor_init(C.byref(bus))==1 and events==expected)
for fail in range(1,10):
    calls=0;events.clear();fail_at=fail
    check('C MPU propagates failed bus operation '+str(fail),lib.sensor_init(C.byref(bus))==0 and calls==fail)
fail_at=-1;calls=0;identity=0x68;events.clear()
check('C MPU rejects wrong WHO_AM_I',not lib.sensor_init(C.byref(bus)) and calls==1)
identity=0x71;xyz=(F*3)();events.clear()
check('C accelerometer burst order and signed scaling',lib.sensor_read(C.byref(bus),xyz)==1 and list(xyz)==[1.,-1.,.5] and events==[['read',0x3b,6]])
calls=0;fail_at=1;xyz=(F*3)(7,8,9)
check('C read failure preserves output',not lib.sensor_read(C.byref(bus),xyz) and list(xyz)==[7.,8.,9.])
for v,expected_v in [(0,0),(0x7fff,32767),(0x8000,-32768),(0xffff,-1)]:
    check('C signed boundary '+hex(v),lib.decode_signed(v>>8,v&255)==expected_v)
class Sequence(C.Structure):_fields_=[('a',P(B)),('b',P(B)),('count',C.c_size_t),('byte',C.c_size_t),('bit',U)]
lib.sequence_begin.argtypes=[P(Sequence),P(B),P(B),C.c_size_t]
lib.sequence_step.argtypes=[P(Sequence),P(U),P(U)]
aa=(B*2)(0x81,0x42);bb=(B*2)(0x7e,0xbd);seq=Sequence();x=U();y=U()
check('C sequence rejects empty input',not lib.sequence_begin(C.byref(seq),aa,bb,0))
check('C sequence initializes',lib.sequence_begin(C.byref(seq),aa,bb,2)==1)
got=[]
for i in range(48):lib.sequence_step(C.byref(seq),C.byref(x),C.byref(y));got.append((x.value,y.value))
expected_bits=[(v>>b)&1 for v in [0x81,0x42]*3 for b in range(7,-1,-1)]
check('C sequence MSB-first byte transitions and wrap',got==[(v,1-v) for v in expected_bits])
(out/'host_results.txt').write_text('\n'.join(results)+'\n',encoding='utf-8')
print('\n'.join(results));print('TOTAL',len(results))
