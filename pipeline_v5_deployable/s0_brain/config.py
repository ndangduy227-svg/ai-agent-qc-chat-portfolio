from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


S0_DIR = Path(__file__).resolve().parent
PIPELINE_DIR = S0_DIR.parent
BASE_DIR = PIPELINE_DIR.parent


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass


def load_dotenv(path: Path | None = None) -> None:
    env_path = path or (BASE_DIR / ".env")
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def env_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def env_str(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    return value if value not in (None, "") else default


def make_run_id() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


@dataclass(frozen=True)
class AppConfig:
    base_dir: Path
    pipeline_dir: Path
    result_root: Path
    result_dir: Path
    run_id: str
    batch_size: int
    start_page: int
    per_page: int
    filum_org_id: str
    filum_token: str
    lark_app_id: str
    lark_app_secret: str
    lark_app_token: str
    lark_table_id: str
    publish_enabled: bool

    @property
    def filum_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.filum_token}",
            "Organization-Id": self.filum_org_id,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def require_filum(self) -> None:
        missing = []
        if not self.filum_token:
            missing.append("FILUM_TOKEN")
        if not self.filum_org_id:
            missing.append("FILUM_ORG_ID")
        if missing:
            raise RuntimeError(f"Missing required Filum config: {', '.join(missing)}")

    def require_lark(self) -> None:
        missing = [
            name
            for name, value in {
                "LARK_APP_ID": self.lark_app_id,
                "LARK_APP_SECRET": self.lark_app_secret,
                "LARK_APP_TOKEN": self.lark_app_token,
                "LARK_TABLE_ID": self.lark_table_id,
            }.items()
            if not value
        ]
        if missing:
            raise RuntimeError(f"Missing required Lark config: {', '.join(missing)}")


def get_config(
    run_id: str | None = None,
    batch_size: int | None = None,
    start_page: int | None = None,
    publish_enabled: bool | None = None,
) -> AppConfig:
    configure_stdout()
    load_dotenv()

    resolved_run_id = run_id or os.environ.get("V5_RUN_ID") or make_run_id()
    result_root = Path(env_str("V5_RESULT_ROOT", str(BASE_DIR / "v5_results"))).resolve()
    result_dir = result_root / resolved_run_id
    result_dir.mkdir(parents=True, exist_ok=True)

    if publish_enabled is None:
        publish_enabled = os.environ.get("V5_PUBLISH", "").lower() in {"1", "true", "yes"}

    return AppConfig(
        base_dir=BASE_DIR,
        pipeline_dir=PIPELINE_DIR,
        result_root=result_root,
        result_dir=result_dir,
        run_id=resolved_run_id,
        batch_size=batch_size if batch_size is not None else env_int("V5_BATCH_SIZE", 200),
        start_page=start_page if start_page is not None else env_int("V5_START_PAGE", 1),
        per_page=env_int("V5_PER_PAGE", 100),
        filum_org_id=env_str("FILUM_ORG_ID"),
        filum_token=env_str("FILUM_TOKEN"),
        lark_app_id=env_str("LARK_APP_ID"),
        lark_app_secret=env_str("LARK_APP_SECRET"),
        lark_app_token=env_str("LARK_APP_TOKEN"),
        lark_table_id=env_str("LARK_TABLE_ID"),
        publish_enabled=publish_enabled,
    )


