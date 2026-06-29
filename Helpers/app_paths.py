from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def project_path(*parts) -> str:
    return str(PROJECT_ROOT.joinpath(*parts))


def data_path(filename: str) -> str:
    return project_path("Json Data", filename)


def image_path(*parts) -> str:
    return project_path("Images", *parts)


def resolve_project_path(path) -> str:
    candidate = Path(path)
    if candidate.is_absolute():
        return str(candidate)
    return str(PROJECT_ROOT / candidate)


def project_relative_path(path) -> str:
    candidate = Path(path)
    if not candidate.is_absolute():
        return candidate.as_posix()
    try:
        return candidate.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return candidate.as_posix()
