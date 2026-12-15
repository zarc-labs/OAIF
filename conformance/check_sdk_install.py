"""Build and consume the local review C SDK from an isolated install prefix."""
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(args, cwd):
    subprocess.run(args,cwd=cwd,check=True,timeout=90)


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        build, prefix, consumer = root/"build", root/"prefix", root/"consumer"
        run(["cmake","-S",str(ROOT),"-B",str(build),"-DCMAKE_BUILD_TYPE=Release"],root)
        run(["cmake","--build",str(build),"--config","Release"],root)
        run(["cmake","--install",str(build),"--config","Release","--prefix",str(prefix)],root)
        shutil.copytree(ROOT/"examples/native/sdk_consumer",consumer)
        run(["cmake","-S",str(consumer),"-B",str(root/"consumer-build"),
             "-DCMAKE_BUILD_TYPE=Release",f"-DCMAKE_PREFIX_PATH={prefix}",
             "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF","-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF"],root)
        run(["cmake","--build",str(root/"consumer-build"),"--config","Release"],root)
        run(["ctest","--test-dir",str(root/"consumer-build"),"-C","Release","--output-on-failure"],root)
    print("Installed review C and C++ consumer checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
