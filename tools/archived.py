"""Open historical validation inputs from local Git objects for one command."""
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
REVISIONS = {
    "v0.3.0": "44a17bd4a5e10aa1254263fa40157a950a14751d",
    "v0.4.0": "e63c26fa74bf858551b63367bb15ed945164a903",
}


@contextmanager
def snapshot(tag, *paths):
    try:
        data = subprocess.check_output(
            ["git", "archive", "--format=zip", REVISIONS[tag], "--", *paths], cwd=ROOT
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        raise SystemExit(
            f"Historical data requires a Git checkout with {tag}. "
            f"Fetch it with 'git fetch origin tag {tag}'."
        ) from exc
    with TemporaryDirectory() as temp, ZipFile(BytesIO(data)) as archive:
        archive.extractall(temp)
        yield Path(temp)


@contextmanager
def inventory_tables(project):
    directory = ROOT / "inventory" / project
    if any(directory.glob("*.tsv.xz")):
        # A partial local regeneration must fail validation, never mix revisions.
        yield directory
    else:
        with snapshot("v0.4.0", f"inventory/{project}/*.tsv.xz") as tree:
            yield tree / "inventory" / project
