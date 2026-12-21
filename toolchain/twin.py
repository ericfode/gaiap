"""Run two programs with the same arguments, note whether they agree and answer as the first one did."""

import re
import subprocess
import sys


def main():
    log, first, second, *arguments = sys.argv[1:]
    left, right = (subprocess.run([program, *arguments], stdin=subprocess.DEVNULL, capture_output=True)
                   for program in (first, second))
    agree = observed(left) == observed(right)
    with open(log, "a") as out:
        out.write("same\n" if agree else f"different: {arguments}: {observed(left)!r:.300} and {observed(right)!r:.300}\n")
    if not agree:
        raise SystemExit("The programs of the two compilers differ")
    sys.stdout.buffer.write(left.stdout)
    sys.stderr.buffer.write(left.stderr)
    sys.stdout.flush()
    raise SystemExit(left.returncode if left.returncode >= 0 else 128 - left.returncode)


def observed(run):
    if run.returncode >= 0:
        return run.returncode, run.stdout, run.stderr
    place = re.search(rb"/([^/]+/src/[^:]+)\.r[st]:(\d+):", run.stderr)
    return "stopped", run.stdout, place and place.groups()


if __name__ == "__main__":
    main()
