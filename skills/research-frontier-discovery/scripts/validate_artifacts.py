#!/usr/bin/env python3
"""Compatibility entry point for validating a research-frontier run."""

from __future__ import annotations

import sys

from runctl import main


if __name__ == "__main__":
    raise SystemExit(main(["validate", *sys.argv[1:]]))
