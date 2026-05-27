from __future__ import annotations

import argparse
import sys
from pathlib import Path

CURRENT_FILE = Path(__file__).resolve()
BACKEND_ROOT = CURRENT_FILE.parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.service.db_import_executor import (  # noqa: E402
    DatabaseImportConfigurationError,
    DatabaseImportExecutionError,
)
from app.service.structured_spot_import_service import (  # noqa: E402
    DEFAULT_DATA_DIR,
    DEFAULT_PREVIEW_OUTPUT,
    DEFAULT_SQL_OUTPUT,
    execute_structured_spot_import,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute structured scenic spot import into PostgreSQL/Supabase.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="Directory containing the structured scenic spot docx.")
    parser.add_argument("--preview-output", type=Path, default=DEFAULT_PREVIEW_OUTPUT, help="Path to output structured preview JSON.")
    parser.add_argument("--sql-output", type=Path, default=DEFAULT_SQL_OUTPUT, help="Path to output generated import SQL.")
    args = parser.parse_args()

    try:
        preview, preview_path, sql_path, result = execute_structured_spot_import(
            data_dir=args.data_dir,
            preview_output=args.preview_output,
            sql_output=args.sql_output,
        )
    except DatabaseImportConfigurationError as exc:
        print(f"Configuration error: {exc}")
        raise SystemExit(2) from exc
    except DatabaseImportExecutionError as exc:
        print(f"Execution error: {exc}")
        raise SystemExit(3) from exc

    print("Structured scenic spot import executed successfully.")
    print(f"  Document ID   : {preview.document_id}")
    print(f"  Scenic area ID: {preview.scenic_area_id}")
    print(f"  Rows imported : {result.rows}")
    print(f"  Preview JSON  : {preview_path}")
    print(f"  SQL artifact  : {sql_path}")


if __name__ == "__main__":
    main()
