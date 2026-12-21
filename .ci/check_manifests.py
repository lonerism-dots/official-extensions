import re
import sys
import tomllib
from pathlib import Path


ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SCHEMA_VERSION = 1


def require_file(directory, relative):
    path = directory / relative
    if not path.resolve().is_relative_to(directory.resolve()) or not path.is_file():
        raise ValueError(f"{relative}: expected a file within the extension")
    return path


def read_toml(directory, relative):
    with require_file(directory, relative).open("rb") as file:
        return tomllib.load(file)


def check_paths(directory, theme, field):
    paths = theme.get(field, [])
    if not isinstance(paths, list):
        raise ValueError(f"theme.{field} must be a list of relative paths")
    for path in paths:
        if not isinstance(path, str) or any(part in ("", ".", "..") for part in path.split("/")):
            raise ValueError(f"theme.{field} must contain relative file paths")
        if field == "templates" and (
            not path.endswith(".tpl") or Path(path).name[:-4] in ("", ".", "..")
        ):
            raise ValueError("theme.templates must contain paths to .tpl files")
        require_file(directory, path)


def check_extension(directory):
    if directory.is_symlink():
        raise ValueError("extension directory must not be a symbolic link")
    manifest = read_toml(directory, "manifest.toml")
    for field in ("id", "type", "name", "author"):
        if not isinstance(manifest.get(field), str) or not manifest[field]:
            raise ValueError(f"{field} must be non-empty text")
    if not ID.fullmatch(manifest["id"]) or manifest["id"] != directory.name:
        raise ValueError("id must match the extension directory")
    if not ID.fullmatch(manifest["type"]):
        raise ValueError("type must be a valid extension category")
    schema = manifest.get("schemaVersion")
    if type(schema) is not int or schema != SCHEMA_VERSION:
        raise ValueError("unsupported schemaVersion")
    if "description" in manifest and not isinstance(manifest["description"], str):
        raise ValueError("description must be text")

    if manifest["type"] == "theme":
        theme = manifest.get("theme")
        if not isinstance(theme, dict):
            raise ValueError("theme needs a table")
        check_paths(directory, theme, "templates")
        check_paths(directory, theme, "scripts")
        if (directory / "colors.toml").exists():
            read_toml(directory, "colors.toml")


def main():
    root = Path(__file__).resolve().parents[1]
    extensions = sorted(
        path for path in root.iterdir() if path.is_dir() and not path.name.startswith(".")
    )
    if not extensions:
        print("No extension directories found", file=sys.stderr)
        return 1
    failed = False
    for directory in extensions:
        try:
            check_extension(directory)
        except (OSError, ValueError) as error:
            print(f"{directory.name}: {error}", file=sys.stderr)
            failed = True
    if failed:
        return 1
    print(f"{len(extensions)} extension manifests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
