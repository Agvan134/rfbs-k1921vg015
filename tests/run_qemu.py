"""Run production algorithm headers on QEMU virt/RV32 with actual newlib math.
This is not a K1921VG015 peripheral simulation and does not load course.elf.
"""
from pathlib import Path
import os,subprocess,shutil
root=Path(__file__).resolve().parents[1];os.chdir(root)
suffix='.exe' if os.name=='nt' else ''
gcc=shutil.which('riscv64-unknown-elf-gcc'+suffix)
gcc=str(Path(os.environ['RISCV_BIN'])/('riscv64-unknown-elf-gcc'+suffix)) if 'RISCV_BIN' in os.environ else gcc or str(root.parent/'tools/sc-dt/riscv-gcc/bin/riscv64-unknown-elf-gcc.exe')
qemu=os.environ.get('QEMU_RISCV32') or shutil.which('qemu-system-riscv32'+suffix) or str(root.parent/'tools/sc-dt/tools/bin/qemu-system-riscv32.exe')
Path('checks').mkdir(exist_ok=True)
args=[gcc,'-march=rv32imfc_zicsr','-mabi=ilp32f','-msmall-data-limit=0','-mno-relax',
      '-O2','-Wall','-Wextra','-Werror','-nostartfiles','-Isrc',
      'tests/qemu_start.S','tests/qemu_check.c','-Ttests/qemu.ld',
      '-Wl,--gc-sections','-lm','-lc','-lgcc','-o','checks/qemu_check.elf']
subprocess.run(args,check=True)
try:
    p=subprocess.run([qemu,'-M','virt','-nographic','-bios','none','-kernel','checks/qemu_check.elf'],
                     stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=20)
    msg='QEMU virt RV32 production-header checks: exit '+str(p.returncode)+'\n'+p.stdout.decode(errors='replace')
except subprocess.TimeoutExpired:
    msg='FAIL: QEMU timeout (20 s)\n';Path('checks/qemu_results.txt').write_text(msg);raise
Path('checks/qemu_results.txt').write_text(msg,encoding='utf-8');print(msg)
if p.returncode:raise SystemExit(p.returncode)
