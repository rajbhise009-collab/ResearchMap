"""Record what the disagreement check has covered in every grown library (reasoning/coverage.json), and the papers
weekly growth does not check among themselves (grow/backlog.json). Free: the
shortlist uses cached vectors only, and a missing vector stops it instead of calling the embedding API.

  python tools/grow/bulk_coverage.py
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
WORKERS = 2                                     # each holds one library's vectors in memory


class NoPaidEmbedding:
    def embed(self, texts):
        raise RuntimeError(f"{len(texts)} claims have no vector: run tools/grow/bulk_embed.py first")


def one(slug: str) -> str:
    from backend.app.corpus import multi_domain_reason as R
    from backend.app.corpus.multi_domain_reason_incremental import write_coverage
    exts = R.load_extractions(slug)
    pairs = R.compute_shortlist(exts, use_real_embeddings=True, slug=slug, embed_client=NoPaidEmbedding())
    c = write_coverage(slug, exts, pairs, threshold=R.LIBRARY_THRESHOLD, max_per_claim=R.LIBRARY_MAX_PER_CLAIM,
                       note="updated after the bulk run")
    from backend.app.grow import core
    was = subprocess.run(["git", "show", f"origin/main:data/domains/{slug}/prelabelled.json"], cwd=REPO,
                         capture_output=True, text=True)
    old = {f"openalex:{e['wid']}" for e in json.loads(was.stdout)["entries"]} if was.returncode == 0 else set()
    if not old or len(old) < len(exts):          # after the merge main holds the run: never overwrite the record with it
        core.write_backlog(slug, ref=dt.date.today(), published_ids=old)
    return f"{slug}: {c['classified_pairs']} of {c['shortlist_pairs']} closest pairs checked"


def main() -> int:
    from backend.app.grow.core import grow_slugs
    with ProcessPoolExecutor(WORKERS) as ex:
        for line in ex.map(one, grow_slugs()):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
