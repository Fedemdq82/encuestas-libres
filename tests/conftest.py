import os
import sys
import tempfile
from pathlib import Path

# Cada corrida de pruebas escribe en una carpeta temporal, nunca en datos/.
os.environ["ENCUESTAS_DATOS"] = tempfile.mkdtemp(prefix="encuestas-test-")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

FIXTURES = Path(__file__).parent / "fixtures"
