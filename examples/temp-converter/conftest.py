"""Created by the factory: puts src/ on the import path for tests."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
