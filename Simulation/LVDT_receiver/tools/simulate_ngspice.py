"""Run the delivered netlists with ngspice + KLU, without changing vendor models.

Example: python tools/simulate_ngspice.py Receiver_Static --ngspice ngspice
Use --cm-dir only if the installation does not automatically load XSPICE modules.
"""
from pathlib import Path
import argparse,subprocess,shutil,re,sys

PROJECT=Path(__file__).resolve().parent.parent
CASES=['Receiver_Static','Receiver_Static_Negative','Receiver_Null',
       'Receiver_Moving_Core','Receiver_AC','ADC_Driver_Load','ADC_Driver_Unloaded']

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cases',nargs='*',default=['Receiver_Static'],choices=CASES)
    p.add_argument('--ngspice',default=shutil.which('ngspice') or 'ngspice')
    p.add_argument('--cm-dir',type=Path)
    p.add_argument('--timeout',type=float,default=600)
    a=p.parse_args()
    run=PROJECT/'ngspice_runs';run.mkdir(exist_ok=True)
    init='set ngbehavior=ps\nset filetype=ascii\noption klu\nset numdgt=15\n'
    if a.cm_dir:
        modules=sorted(a.cm_dir.resolve().glob('*.cm'))
        if not modules:p.error('--cm-dir contains no .cm files')
        # ngspice 42's codemodel command retains quote characters literally.
        # Relative local copies also work when the project path contains spaces.
        cm_local=run/'xspice_modules';cm_local.mkdir(exist_ok=True)
        for m in modules:
            if any(ch.isspace() for ch in m.name):p.error('XSPICE module name contains whitespace')
            shutil.copy2(m,cm_local/m.name)
            init+=f'codemodel xspice_modules/{m.name}\n'
    (run/'.spiceinit').write_text(init)
    for name in a.cases:
        s=(PROJECT/(name+'.cir')).read_text()
        # LTspice internal-node separator differs from ngspice.
        s=s.replace('XCOIL:','XCOIL.')
        s=re.sub(r'(?mi)^\.tran\s+0\s+(\S+)\s+(\S+)\s+(\S+)',
                 lambda m:f'.tran {m[3]} {m[1]} {m[2]} {m[3]}',s)
        for rel in re.findall(r'^\.include\s+"([^"]+)"',s,re.M|re.I):
            s=s.replace('"'+rel+'"','"'+(PROJECT/rel).resolve().as_posix()+'"')
        s=s.replace('\n.end\n','\n.options rshunt=1e12 itl1=500\n.end\n')
        deck=run/(name+'.cir');deck.write_text(s)
        log=run/(name+'.log');raw=run/(name+'.raw')
        print('Running',name,flush=True)
        done=subprocess.run([a.ngspice,'-b','-o',str(log),'-r',str(raw),str(deck)],
                            cwd=run,timeout=a.timeout,check=False)
        output=log.read_text(errors='replace') if log.exists() else ''
        if done.returncode or 'aborted' in output or 'No. of Data Rows' not in output:
            print(output[-3000:],file=sys.stderr)
            raise SystemExit(f'{name} did not complete; see {log}')
        print('Completed:',raw)

if __name__=='__main__':main()
