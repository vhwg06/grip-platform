import sys,subprocess
from pathlib import Path
D=Path('/workspace/shared/grip-qa-results/visual-r4')
for f in ('cancel-r7.py','transitions-r7.py','cms-verify.py','supplement.py'):
 subprocess.run([sys.executable,str(D/f)],check=False)
