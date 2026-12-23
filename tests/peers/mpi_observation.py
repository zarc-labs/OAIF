"""Local two-rank test peer invoked only by the native binding campaign."""
import json,sys
from oaif.contract import load
from tools.native import plan,mpi_local_peer
doc=load(sys.argv[1])
p=plan(doc,"count","mpi_openmpi_u32")
r=mpi_local_peer(doc,p,sys.argv[2])
if r is not None: print(json.dumps(r))
