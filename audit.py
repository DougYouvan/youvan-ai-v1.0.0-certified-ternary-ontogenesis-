#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from independent_verifier import verify

parser = argparse.ArgumentParser()
parser.add_argument("--compact", action="store_true", help="skip replay of non-theorem lineage witnesses")
parser.add_argument("--results", default="results")
args = parser.parse_args()
verify(Path(args.results), lineage=not args.compact)
