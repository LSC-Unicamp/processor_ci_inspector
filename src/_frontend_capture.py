"""Record the selected frontend's actual arguments, then invoke it."""

import json
import os
import sys


if __name__ == "__main__":
    frontend, log, *args = sys.argv[1:]
    argv = [frontend, *args]
    record = json.dumps({"argv": argv, "cwd": os.getcwd()}) + "\n"
    fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, record.encode("utf-8"))
    finally:
        os.close(fd)
    os.execv(frontend, argv)
