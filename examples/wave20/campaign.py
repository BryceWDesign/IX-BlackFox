"""Execute the synthetic multi-domain model-identification campaign."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ix_blackfox.authority_crypto.encoding import canonical_bytes
from ix_blackfox.engineering.campaign import run_campaign


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    report = run_campaign()
    args.output.write_bytes(canonical_bytes(report))
    print(json.dumps(report['summary'], indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
