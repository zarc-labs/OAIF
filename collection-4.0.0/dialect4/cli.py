"""Offline authoring CLI for the independent dialect."""
import argparse
from pathlib import Path
from model import FORMAT, Contract, read_json, canonical
from project import project
from sdk import python_sdk, javascript_sdk, rust_sdk

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=FORMAT)
    parser.add_argument("command",choices=("project","validate","python-sdk","javascript-sdk","rust-sdk","conformance"))
    parser.add_argument("file",type=Path)
    args=parser.parse_args()
    doc=read_json(args.file)
    c=project(doc) if args.command=="project" else Contract(doc)
    if args.command=="python-sdk": print(python_sdk(c),end="")
    elif args.command=="javascript-sdk": print(javascript_sdk(c),end="")
    elif args.command=="rust-sdk": print(rust_sdk(c),end="")
    elif args.command=="conformance":
        from conformance import corpus
        print(corpus(c),end="")
    else: print(canonical(c.declaration()))
if __name__=="__main__": main()
