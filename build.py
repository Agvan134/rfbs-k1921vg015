"""Build with installed Syntacore GCC. Run from any working directory."""
from pathlib import Path
import subprocess, os, shutil, sys, zipfile, hashlib
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sdk=ROOT/'sdk'
if not sdk.exists():
    archive=ROOT/'vendor/niiet-sdk.zip'
    expected=(ROOT/'vendor/niiet-sdk.sha256').read_text().split()[0]
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=expected:
        raise RuntimeError('SDK archive checksum mismatch')
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            dest=(sdk/item.filename).resolve()
            if not dest.is_relative_to(sdk.resolve()): raise RuntimeError('Unsafe SDK archive path')
        z.extractall(sdk)
suffix='.exe' if os.name=='nt' else ''
found=shutil.which('riscv64-unknown-elf-gcc'+suffix)
default_bin=str(Path(found).parent) if found else str(ROOT.parent/'tools/sc-dt/riscv-gcc/bin')
bin=Path(os.environ.get('RISCV_BIN',default_bin))
gcc=str(bin/('riscv64-unknown-elf-gcc'+suffix))
if not Path(gcc).is_file():
    raise SystemExit('Set RISCV_BIN to the Syntacore GCC bin directory, or add it to PATH')
flags=['-march=rv32imfc_zicsr','-mabi=ilp32f','-msmall-data-limit=8','-mstrict-align',
       '-mno-save-restore','-O2','-ffunction-sections','-fdata-sections','-std=gnu11',
       '-Wall','-Wextra','-DHSECLK_VAL=16000000','-DUSE_LIBC','-DRETARGET','-DSYSCLK_PLL','-DCKO_NONE',
       '-Isrc','-Isdk/platform/Device/K1921VG015/include',
       '-Isdk/platform/retarget/Template/K1921VG015','-Isdk/hardware/bsp/NIIET-DEV-K1921VG015']
def run(args):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    text=p.stdout.decode('utf-8',errors='replace'); print(text,end='')
    log.append(text)
    if p.returncode: raise RuntimeError('Command failed: '+str(args))
log=[]
Path('build').mkdir(exist_ok=True)
try:
    subprocess.run([sys.executable,'generate_tm1637.py'],check=True)
    common=list(Path('sdk/platform/Device/K1921VG015/source').glob('*.c'))
    common+=list(Path('sdk/platform/Device/K1921VG015/source').glob('*.S'))
    common += [Path('sdk/platform/retarget/Template/K1921VG015/retarget.c'),Path('sdk/hardware/bsp/NIIET-DEV-K1921VG015/bsp.c')]
    objects=[]
    for src in common:
        obj='build/'+src.stem+'.o'; run([gcc,*flags,'-c',str(src),'-o',obj]); objects.append(obj)
    for name,extra in [('lab2',[]),('lab3',[]),('lab3_preview',['-DLED_PREVIEW=1']),('course',[])]:
        src='src/'+('lab3' if name=='lab3_preview' else name)+'_main.c'
        if not Path(src).exists(): raise RuntimeError('Missing source: '+src)
        obj='build/'+name+'.o'; run([gcc,*flags,*extra,'-Werror','-c',src,'-o',obj])
        elf='build/'+name+'.elf'
        run([gcc,*flags,'-nostartfiles','-Wl,--gc-sections',
             '-Tsdk/platform/Device/K1921VG015/ldscripts/k1921vg015_flash.ld',
             '-Lsdk/platform/Device/K1921VG015/ldscripts','-Wl,-Map,build/'+name+'.map',
             *objects,obj,'-lm','-lc','-lgcc','-o',elf])
        run([str(bin/('riscv64-unknown-elf-objcopy'+suffix)),'-O','binary',elf,'build/'+name+'.bin'])
        run([str(bin/('riscv64-unknown-elf-size'+suffix)),elf])
        print('BUILT',name); log.append('BUILT '+name+'\n')
finally:
    Path('build/build.log').write_text(''.join(log),encoding='utf-8')
