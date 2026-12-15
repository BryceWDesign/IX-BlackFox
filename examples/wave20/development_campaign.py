"""Run the bounded cumulative-development campaign and retain full evidence."""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

from ix_blackfox.authority_crypto.encoding import canonical_bytes
from ix_blackfox.engineering.development_campaign import run_campaign


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--trials', type=int, default=1)
    args = parser.parse_args()
    result = run_campaign(args.trials)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(gzip.compress(canonical_bytes(result), mtime=0))
    print(json.dumps(result['summary'], indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
