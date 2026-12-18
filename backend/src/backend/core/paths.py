from pathlib import Path

# `backend/src/backend/core/paths.py` -> up 3 -> `backend/src/backend` -> `contracts`
CONTRACTS_DIR = Path(__file__).resolve().parent.parent / "contracts"