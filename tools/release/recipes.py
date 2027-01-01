"""Find runnable BLOOD examples in the starter's component catalog."""
import argparse
import json
from pathlib import Path
import string
import subprocess


_ASCII_LOWER = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)


def story_label(name):
    """Format the group and first variant separator as in kit-gallery."""
    for prefix in ("ui-", "rune-", "components-"):
        if name.startswith(prefix):
            name = name[len(prefix):]
            break
    return name.replace("--", " · ", 1).replace("-", " ")


def filtered_recipes(entries, query):
    """Match all tokens in catalog order, as in Rune kit-gallery's filtered_stories."""
    tokens = query.translate(_ASCII_LOWER).split()
    for entry in entries:
        names = [entry["test"], entry.get("symbol", ""), *entry["controls"], *entry["elements"]]
        raw = " ".join(names).translate(_ASCII_LOWER)
        if all(token in raw for token in tokens):
            yield entry
            continue
        label = " ".join(map(story_label, names)).translate(_ASCII_LOWER)
        if all(token in raw or token in label for token in tokens):
            yield entry


def run_recipe(entries, matches):
    """Only run a test when BLOOD's substring filter also isolates it."""
    if len(matches) != 1:
        raise ValueError(f"--run requires one matching example, found {len(matches)}")
    name = matches[0]["test"]
    if not name.strip() or sum(name.casefold() in row["test"].casefold() for row in entries) != 1:
        raise ValueError(f"Cannot isolate BLOOD test {name!r} using -k")
    from compiler_env import child_env
    return subprocess.run(["blood", "test", "-k", name], env=child_env()).returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="Run a single matching example with BLOOD")
    parser.add_argument("terms", nargs="*", help="Test, symbol or component names")
    args = parser.parse_args()
    try:
        catalog = json.loads(Path("components.json").read_bytes())
        matches = list(filtered_recipes(catalog["recipes"], " ".join(args.terms)))
        for recipe in matches:
            location = recipe["file"]
            if "symbol" in recipe:
                location += ":" + recipe["symbol"]
            print(f'{location}  {recipe["test"]}', flush=True)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(f"Cannot read starter components.json ({error})")
    if args.run:
        try:
            raise SystemExit(run_recipe(catalog["recipes"], matches))
        except ValueError as error:
            parser.error(str(error))
        except OSError as error:
            parser.error(f"Cannot start BLOOD ({error})")
