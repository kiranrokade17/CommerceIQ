"""Execute clean copies and keep all generated outputs out of version control."""

import asyncio
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from traitlets.config import Config

ROOT = Path(__file__).resolve().parents[1]


def main():
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    config = Config()
    config.KernelManager.transport_encryption = "required"
    for path in sorted((ROOT / "notebooks").glob("*.ipynb")):
        document = nbformat.read(path, as_version=4)
        nbformat.validate(document)
        client = NotebookClient(
            document, timeout=180, kernel_name="python3", config=config
        )
        client.execute(cwd=str(ROOT))
        target = ROOT / "reports" / path.name
        target.parent.mkdir(exist_ok=True)
        nbformat.write(document, target)
        print(f"{path.name} passed")


if __name__ == "__main__":
    main()
