"""Export Qwen4 study metrics without changing raw evidence.

The native metric definition lives in ``suite/aggregate.py``.  Its
``analyze(root)`` expects *root* to contain one or more condition directories;
each condition directory must contain ``launch.json`` and the runner output
subdirectories (``short/``, ``long/``, ``context/``, ``speed/``).  ``launch.json``
must at least provide ``lane``, ``candidate``, ``load_ready_s`` and
``engine_sha256``.  This helper deliberately leaves absent fields as blank
(CSV) / ``None`` (JSON), never zero-filling missing observations.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path
from typing import Any, Iterable


HERE = Path(__file__).resolve().parent
SUITE = HERE / "suite"
if str(SUITE) not in sys.path:
    sys.path.insert(0, str(SUITE))
import aggregate  # noqa: E402  (the study's frozen implementation)


CSV_FIELDS = [
    "condition", "analysis", "case", "round", "stage", "result_file",
    "strict_pass", "length_qualified", "wall_s", "prefill_tokens_s",
    "decode_tokens_s", "native_prefill_tokens", "native_prefill_ms",
    "native_decode_tokens", "native_decode_ms", "api_input_tokens",
    "api_output_tokens", "api_total_tokens", "cache_tokens",
    "system_used_peak_bytes", "vram_peak_bytes", "gtt_peak_bytes", "error",
]


def _flat(row: dict[str, Any], condition: str, analysis: str, case: str,
          stage: str | None = None) -> dict[str, Any]:
    native = row.get("native") or {}
    usage = row.get("usage") or {}
    resources = row.get("resources") or {}
    return {
        "condition": condition, "analysis": analysis, "case": case,
        "round": row.get("round"), "stage": stage,
        "result_file": row.get("result_file"),
        "strict_pass": row.get("strict_pass"),
        "length_qualified": row.get("length_qualified"),
        "wall_s": row.get("elapsed_s"),
        "prefill_tokens_s": native.get("prefill_tokens_s"),
        "decode_tokens_s": native.get("decode_tokens_s"),
        "native_prefill_tokens": native.get("prefill_tokens_measured") if native.get("prefill_calls_measured") else None,
        "native_prefill_ms": native.get("prefill_ms_measured") if native.get("prefill_calls_measured") else None,
        "native_decode_tokens": native.get("decode_tokens_measured") if native.get("decode_calls_measured") else None,
        "native_decode_ms": native.get("decode_ms_measured") if native.get("decode_calls_measured") else None,
        "api_input_tokens": usage.get("prompt_tokens"),
        "api_output_tokens": usage.get("completion_tokens"),
        "api_total_tokens": usage.get("total_tokens"),
        "cache_tokens": native.get("cached_tokens"),
        "system_used_peak_bytes": resources.get("system_used_peak_bytes"),
        "vram_peak_bytes": resources.get("vram_peak_bytes"),
        "gtt_peak_bytes": resources.get("gtt_peak_bytes"),
        "error": row.get("error"),
    }


def _iter_rows(result: dict[str, Any]) -> Iterable[dict[str, Any]]:
    for condition, data in result.get("conditions", {}).items():
        for source, analysis in (("short", "short"), ("depth_diagnostic", "depth"),
                                 ("long_context", "long_context"), ("vision", "vision")):
            for case, summary in data.get(source, {}).items():
                for row in summary.get("raw_rounds", []):
                    yield _flat(row, condition, analysis, case)
        long_data = data.get("long_horizon", {})
        episodes = long_data.get("episode", {}).get("raw_rounds", [])
        episode_paths = {row["round"]: row.get("result_file") for row in episodes}
        for row in episodes:
            yield _flat(row, condition, "long_episode", "LH01")
        for case, summary in long_data.get("stages", {}).items():
            for row in summary.get("raw_rounds", []):
                yield _flat({**row, "result_file": episode_paths.get(row.get("round"))},
                            condition, "long_stage", "LH01", case)
        for case, summary in data.get("speed_probes", {}).items():
            for row in summary.get("raw_rounds", []):
                flat = _flat(row, condition, "speed", case)
                tokens = (row.get("usage") or {}).get("completion_tokens")
                flat["length_qualified"] = (tokens == 512) if tokens is not None else None
                yield flat


def _qualifying_median(qualified: list[dict[str, Any]], field: str) -> float | None:
    values = [(row.get("native") or {}).get(field) for row in qualified]
    values = [value for value in values if aggregate.numeric(value)]
    return statistics.median(values) if values else None


def speed_analysis(result: dict[str, Any]) -> dict[str, Any]:
    """Report exact-512 speed rounds and medians over strict/qualified rows."""
    out: dict[str, Any] = {}
    for condition, data in result.get("conditions", {}).items():
        probes = out.setdefault(condition, {})
        for kind, summary in data.get("speed_probes", {}).items():
            rows = summary.get("raw_rounds", [])
            exact = [row for row in rows if (row.get("usage") or {}).get("completion_tokens") == 512
                     and not row.get("error")]
            cold = [row for row in exact if row["native"].get("cached_tokens") == 0]
            probes[kind] = {
                "exact_512_rounds": [row.get("round") for row in exact],
                "rounds": len(rows),
                "exact_512_count": len(exact),
                "exact_512_cache_tokens": [row["native"].get("cached_tokens") for row in exact],
                "qualifying_wall_median_s": aggregate.median_complete(row.get("elapsed_s") for row in exact),
                "qualifying_prefill_median_tokens_s": _qualifying_median(exact, "prefill_tokens_s"),
                "qualifying_decode_median_tokens_s": _qualifying_median(exact, "decode_tokens_s"),
                "zero_cache_512_count": len(cold),
                "zero_cache_wall_median_s": aggregate.median_complete(row.get("elapsed_s") for row in cold),
                "zero_cache_prefill_median_tokens_s": _qualifying_median(cold, "prefill_tokens_s"),
                "zero_cache_decode_median_tokens_s": _qualifying_median(cold, "decode_tokens_s"),
            }
    return out


def add_vision(analyzed: dict[str, Any], root: Path) -> None:
    for condition, data in analyzed["conditions"].items():
        cases = {}
        for path in sorted((root / condition / "vision").rglob("result.json")):
            raw = aggregate.load(path)
            response = raw.get("response") or {}
            turns = [{"timings": response.get("timings"), "usage": response.get("usage")}]
            row = aggregate.work_unit(raw, turns, data["lane"], raw.get("elapsed_s"), raw["grade"]["pass"])
            row["result_file"] = path.relative_to(root).as_posix()
            row["resources"] = aggregate.resources(path.parent / "resources.jsonl")
            cases.setdefault(raw["task"], []).append(row)
        data["vision"] = {case: aggregate.summarize(rows) for case, rows in cases.items()}


def export(results: Path, output: Path, editorial: Path | None = None) -> dict[str, Any]:
    """Run the frozen analysis and write JSON, CSV, and a compact visual report."""
    reviews = aggregate.load(editorial)["reviews"] if editorial else None
    analyzed = aggregate.analyze(results, reviews)
    add_vision(analyzed, results)
    rows = list(_iter_rows(analyzed))
    output.mkdir(parents=True, exist_ok=True)
    (output / "metrics.json").write_text(json.dumps(analyzed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (output / "rounds.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    report = {"method": analyzed.get("method"), "speed_analysis": speed_analysis(analyzed),
              "vision_rounds": {name: sum(item["rounds"] for item in condition["vision"].values())
                                for name, condition in analyzed["conditions"].items()},
              "round_rows": len(rows), "notes": [
                  "Native prefill/decode rates use aggregate.native sums within each round.",
                  "Speed medians use rounds with exactly 512 output tokens and a valid value for the metric.",
              ]}
    (output / "visual_round_analysis.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True,
                        help="results root containing condition folders with launch.json")
    parser.add_argument("--output", type=Path, required=True,
                        help="directory for metrics.json, rounds.csv and visual_round_analysis.json")
    parser.add_argument("--editorial", type=Path, help="hash-bound writing and delivery reviews")
    args = parser.parse_args()
    print(json.dumps(export(args.results, args.output, args.editorial), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
