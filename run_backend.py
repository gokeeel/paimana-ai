#!/usr/bin/env python
"""Run PAIMANA-AI backend. Execute from paimana-export/ directory."""
import sys
import os

# Add current dir to Python path so imports work
sys.path.insert(0, os.getcwd())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=True)
