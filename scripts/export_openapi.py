"""Write the API's OpenAPI schema to a JSON file.

The web app generates its TypeScript API types from this file (`make web-types`),
and CI fails if the committed types no longer match the API.

    python -m scripts.export_openapi web/src/api/openapi.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.main import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("output", type=Path, help="where to write the schema (JSON)")
    args = parser.parse_args()

    schema = create_app().openapi()
    output: Path = args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
