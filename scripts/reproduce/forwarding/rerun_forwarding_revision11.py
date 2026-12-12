#!/usr/bin/env python3
"""Run revision-11 forwarding retries in a revision-specific output tree."""

from .rerun_forwarding_revision8 import main


if __name__ == "__main__":
    raise SystemExit(main(11))
