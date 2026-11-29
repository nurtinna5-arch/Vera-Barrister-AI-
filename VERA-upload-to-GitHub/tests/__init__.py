import os
import sys

# Make the project root importable when running `python3 -m unittest discover -s tests`.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
