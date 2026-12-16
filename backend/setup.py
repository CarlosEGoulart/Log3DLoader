"""Bundle the production frontend into the Python wheel."""

from pathlib import Path
import shutil

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildWithFrontend(build_py):
    def run(self):
        frontend = Path(__file__).resolve().parent.parent / "frontend"
        if not (frontend / "dist" / "index.html").is_file():
            raise RuntimeError("Run 'npm ci' and 'npm run build' in frontend/ before building the wheel")
        super().run()
        destination = Path(self.build_lib) / "log3dloader" / "web"
        shutil.copytree(frontend / "dist", destination, dirs_exist_ok=True)


setup(cmdclass={"build_py": BuildWithFrontend})
