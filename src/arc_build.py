"""Rebuild Arc geometry, fit, rinse and structural diagnostics."""
from pathlib import Path
import sys,subprocess
from arc import ARC
from quality import rinse
from engineering import run
def execute(name,argv,save=None):
    result=subprocess.run([sys.executable,'src/'+name+'.py',*argv],capture_output=True,text=True)
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    if save:Path(save).write_text(result.stdout)
if __name__=='__main__':
    Path('data/arc').mkdir(exist_ok=True,parents=True)
    execute('geometry_audit',['--arc','--float32'],'data/arc/geometry.json')
    execute('body_audit',['--plan','Arc','--csv','data/arc/gaps.csv'],'data/arc/body.json')
    execute('assembly_audit',['--arc','--out','data/arc'])
    run(ARC,'data/arc/loads.csv')
    rinse(ARC,'data/arc/rinse.csv')
