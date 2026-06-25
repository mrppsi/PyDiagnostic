from pathlib import Path


def get_project_root():
    return Path(__file__).resolve().parent.parent


def get_report_dir():
    return get_project_root() / "reports"


def get_banner_path():
    return get_project_root() / "banner" / "pengu.png"


def ensure_report_dir(report_dir):
    try:
        report_dir.mkdir(parents=True, exist_ok=True)
    except PermissionError as exc:
        raise RuntimeError(
            "No se pudo crear el directorio de reportes. "
            "Revisa que el proyecto pertenezca a tu usuario."
        ) from exc
    return report_dir
