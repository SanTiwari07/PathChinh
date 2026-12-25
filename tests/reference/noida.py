import sys,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(root/'trajectory.py'),str(root/'data/NDA_1_first120s.csv'),'--bounds','-20','120','44','58','--source','Noida NDA_1 • 120-second excerpt derived from Ali et al., CC BY 4.0 • No hazard labels',*sys.argv[1:]],check=True)
