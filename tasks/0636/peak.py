"""Study 0636: run a command and write its peak memory (kB) to a file:  peak.py <out file> <command …>"""
import resource
import subprocess
import sys

code = subprocess.call(sys.argv[2:])
open(sys.argv[1], "w").write("%d\n" % resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
sys.exit(code)
