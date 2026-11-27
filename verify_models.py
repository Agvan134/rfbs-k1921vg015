"""Independent Python checks. These do NOT execute compiled C firmware."""
from pathlib import Path
import math,json,csv,random,re
from generate_tm1637 import waveform
root=Path(__file__).resolve().parent
out=root/'checks';out.mkdir(exist_ok=True)
results=[]
def check(label,cond):
    if not cond: raise AssertionError(label)
    results.append('PASS '+label)
# Independently unpack the generated arrays and decode the protocol by edges.
states,acks,arrays=waveform([0x06,0x5b,0x4f,0x66])
unpacked=[tuple((a[i//8]>>(7-i%8))&1 for a in arrays) for i in range(len(states))]
check('packed arrays preserve all 208 CLK/DIO states',unpacked==states)
frames=[];frame=None;bits=[];prev=(1,1)
for i,(c,d) in enumerate(unpacked):
    if prev[0]==c==1 and prev[1]!=d:
        if not d: frame=[];bits=[]
        else:
            if frame is not None: frames.append(frame)
            frame=None;bits=[]
    elif prev[0]==0 and c==1 and frame is not None:
        bits.append(d)
        if len(bits)==9:
            check('ACK DIO released at state '+str(i),bits[8]==1 and i in acks)
            frame.append(sum(bits[j]<<j for j in range(8)));bits=[]
    prev=c,d
check('decoded commands: 40 / C0 06 5B 4F 66 / 8A',frames==[[0x40],[0xc0,0x06,0x5b,0x4f,0x66],[0x8a]])
with (out/'tm1637_states.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['state','time_us','CLK','DIO_release','ACK_slot'])
    for i,(c,d) in enumerate(states): w.writerow([i,i*10,c,d,int(i in acks)])
first=[0x81,0x42,0x24,0x18];second=[0x7e,0xbd,0xdb,0xe7]
bits=lambda a:[(v>>b)&1 for v in a for b in range(7,-1,-1)]
a,b=bits(first),bits(second)
check('lab2 32 paired bits and complementary channels',len(a)==32 and all(x+y==1 for x,y in zip(a,b)))
with (out/'lab2_states.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['step','time_s','LED1','LED2'])
    for i in range(64): w.writerow([i,i*.25,a[i%32],b[i%32]])
def angle(v):
    n=math.sqrt(sum(x*x for x in v))
    if not math.isfinite(n) or n<.05: return None
    return math.degrees(math.acos(max(-1,min(1,v[2]/n))))
for deg in (0,30,45,60,90,120,180):
    rad=math.radians(deg)
    check('static angle '+str(deg),abs(angle([math.sin(rad),0,math.cos(rad)])-deg)<1e-6)
check('zero vector rejected',angle([0,0,0]) is None)
check('NaN vector rejected',angle([float('nan'),0,1]) is None)
rng=random.Random(241);s=None;raw=[];filtered=[];rows=[]
for k in range(1000):
    v=[math.sin(math.pi/4)+rng.gauss(0,.02),rng.gauss(0,.02),math.cos(math.pi/4)+rng.gauss(0,.02)]
    s=v[:] if s is None else [old+.1*(new-old) for old,new in zip(s,v)]
    ra,fa=angle(v),angle(s)
    if k>=100:raw.append(ra-45);filtered.append(fa-45)
    rows.append([k/100,*v,ra,fa])
rmse=lambda v:math.sqrt(sum(x*x for x in v)/len(v))
check('EMA reduces synthetic stationary angle RMSE',rmse(filtered)<rmse(raw))
metrics={'raw_rmse_deg':rmse(raw),'filtered_rmse_deg':rmse(filtered),'sample_hz':100,'alpha':.1,'seed':241,
         'scope':'Python mathematical/protocol model; no execution of ELF, no hardware measurements'}
with (out/'tilt_synthetic.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['time_s','ax_g','ay_g','az_g','raw_deg','filtered_deg']);w.writerows(rows)
(out/'metrics.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
(out/'results.txt').write_text('\n'.join(results)+'\n'+json.dumps(metrics,indent=2),encoding='utf-8')
print('\n'.join(results));print(json.dumps(metrics,indent=2))
