from __future__ import annotations

import argparse
import sys
from pathlib import Path

CURRENT_FILE = Path(__file__).resolve()
BACKEND_ROOT = CURRENT_FILE.parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.service.knowledge_import_service import (  # noqa: E402
    DEFAULT_DATA_DIR,
    DEFAULT_JSON_OUTPUT,
    DEFAULT_SQL_OUTPUT,
    build_knowledge_bundle,
    write_bundle_artifacts,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build knowledge import bundle from official scenic docx files.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="Directory containing official docx files.")
    parser.add_argument("--json-output", type=Path, default=DEFAULT_JSON_OUTPUT, help="Path to output structured JSON bundle.")
    parser.add_argument("--sql-output", type=Path, default=DEFAULT_SQL_OUTPUT, help="Path to output Supabase import SQL.")
    args = parser.parse_args()

    bundle = build_knowledge_bundle(args.data_dir)
    json_output, sql_output = write_bundle_artifacts(bundle, args.json_output, args.sql_output)

    print("Knowledge bundle generated successfully.")
    print(f"  JSON: {json_output}")
    print(f"  SQL : {sql_output}")
    print(f"  Documents      : {len(bundle.documents)}")
    print(f"  Scenic records : {len(bundle.scenic_spot_records)}")
    print(f"  Guide sections : {len(bundle.guide_sections)}")
    print(f"  Chunks         : {len(bundle.knowledge_chunks)}")
    print(f"  FAQs           : {len(bundle.faq_items)}")
    if bundle.unmatched_spot_names:
        print("  Unmatched scenic spots:")
        for name in bundle.unmatched_spot_names:
            print(f"    - {name}")


if __name__ == "__main__":
    main()
