import sys,subprocess
from pathlib import Path
D=Path('/workspace/shared/grip-qa-results/visual-r5')
for f in ('header-keyboard.py','qa.py','supplement.py','transitions-r7.py'):
 subprocess.run([sys.executable,str(D/f)],check=False)
