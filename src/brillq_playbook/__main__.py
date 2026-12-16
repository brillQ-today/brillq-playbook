"""`python -m brillq_playbook` runs the same command line tool as `brillq-playbook`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
