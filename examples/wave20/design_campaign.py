"""Run the authored numeric representation and robust design campaign."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ix_blackfox.authority_crypto.encoding import canonical_bytes
from ix_blackfox.engineering.design_campaign import campaign


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = campaign()
    args.output.write_bytes(canonical_bytes(report))
    print(json.dumps(report['summary'], indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
