"""Build the non-actuating monitor in this directory with Python 3 and Zig 0.14.1."""
import os,sys,subprocess
from pathlib import Path
work=Path(__file__).resolve().parent
zig=os.environ.get('ZIG','zig')
def run(*args): subprocess.run([zig,*args],check=True,cwd=work)
if __name__=='__main__':
 run('cc','-target','thumb-freestanding-eabi','-mcpu=cortex_m4','-mfloat-abi=soft','-std=gnu11','-Os','-g0','-ffreestanding','-nostdlib','-Wall','-Wextra','-Werror','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-builtin','-fdata-sections','-ffunction-sections','-Wl,-e,Reset_Handler','-Wl,--gc-sections','-Wl,-T,g474.ld','monitor.c','-o','RBG4-S2-monitor.elf')
 run('objcopy','-O','binary','RBG4-S2-monitor.elf','RBG4-S2-monitor.bin')
 b=(work/'RBG4-S2-monitor.bin').read_bytes()
 assert 512<len(b)<16384 and int.from_bytes(b[:4],'little')==0x20004000
 assert 0x08000201<=int.from_bytes(b[4:8],'little')<0x08000000+len(b)
 print('Flash address 0x08000000,',len(b),'bytes. Keep J13 OFF. No motor load.')

