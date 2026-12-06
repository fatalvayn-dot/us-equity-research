"""Reproduce the dated A/B selection report without changing frozen inputs."""
import argparse
import gzip
import json
from pathlib import Path

from equity_research.forward_review_selection import selection_report
from scripts.forward_score_input import load_score_input, review_component_counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scores", type=Path, default=Path("data/analyst/us-forward-scored-input.json"))
    p.add_argument("--classifications", type=Path, default=Path("data/analyst/us-forward-classifications.json.gz"))
    p.add_argument("--exclusions", type=Path, default=Path("docs/evidence/us-definite-exclusions.json"))
    p.add_argument("--theme-queue", type=Path, default=Path("data/analyst/us-forward-theme-review-queue.json"))
    p.add_argument("--legacy-v1", action="store_true", help="Reproduce archived reverse-symbol ordering")
    p.add_argument("--selected-at", required=True)
    args = p.parse_args()
    scores = load_score_input(args.scores)
    classifications = json.loads(gzip.decompress(args.classifications.read_bytes()))
    exclusions = json.loads(args.exclusions.read_bytes())["exclusions"]
    theme = json.loads(args.theme_queue.read_bytes())
    result = selection_report(scores["scores"], exclusions, classifications["records"], theme["members"],
                              selected_at=args.selected_at, legacy_selected_at=theme["first_documented_at"],
                              component_counts=None if args.legacy_v1 else review_component_counts(args.scores, scores["scores"]))
    result["score_input_sha256"] = scores["manifest_sha256"]
    result["classification_score_input_sha256"] = classifications["score_input_sha256"]
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
