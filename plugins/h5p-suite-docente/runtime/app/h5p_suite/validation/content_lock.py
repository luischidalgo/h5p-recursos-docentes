#!/usr/bin/env python3
"""Hash-only content lock and semantic candidate verification for Phase 4."""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any


def canonical_hash(value: Any) -> str:
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def lock_entries(normalized: dict[str, Any]) -> list[dict[str, Any]]:
    entries = []
    for block in normalized.get("blocks", []):
        payload = block.get("payload")
        entries.append(
            {
                "block_id": block.get("block_id"),
                "kind": block.get("kind"),
                "source_order": block.get("source_order"),
                "payload_sha256": canonical_hash(payload),
            }
        )
    return entries


def lock_document(normalized: dict[str, Any]) -> dict[str, Any]:
    entries = lock_entries(normalized)
    return {
        "schema_version": 1,
        "lock_type": "H5P_CONTENT_LOCK",
        "immutable_by_default": True,
        "source_content_sha256": canonical_hash(entries),
        "entries": entries,
        "payload_values_stored": False,
    }


def candidate_entries(candidate: Path, heading_ids: list[str] | None = None) -> list[dict[str, Any]]:
    with zipfile.ZipFile(candidate) as archive:
        content = json.loads(
            archive.read("content/content.json").decode("utf-8-sig")
        )
    entries = []
    for page_index, page in enumerate(content.get("chapters", [])):
        page_meta = page.get("metadata", {})
        heading_id = (
            heading_ids[page_index]
            if heading_ids is not None and page_index < len(heading_ids)
            else page_meta.get("title")
        )
        entries.append(
            {
                "block_id": heading_id,
                "kind": "heading",
                "page_index": page_index,
                "payload": {"text": page_meta.get("title")},
            }
        )
        for wrapper in page.get("params", {}).get("content", []):
            component = wrapper.get("content") if isinstance(wrapper, dict) else None
            if not isinstance(component, dict):
                component = wrapper
            library = component.get("library", "")
            params = component.get("params", {})
            block_id = component.get("metadata", {}).get("title")
            if library.startswith("H5P.AdvancedText "):
                kind = "text"
                payload = {"html": params.get("text")}
            elif library.startswith("H5P.MultiChoice "):
                kind = "multiple_choice"
                payload = {
                    "question": params.get("question"),
                    "answers": params.get("answers"),
                }
            elif library.startswith("H5P.TrueFalse "):
                kind = "true_false"
                value = params.get("correct")
                payload = {
                    "question": params.get("question"),
                    "correct": value == "true" if value in {"true", "false"} else value,
                }
            elif library.startswith("H5P.Blanks "):
                kind = "fill_in_blanks"
                payload = {
                    "instruction": params.get("text"),
                    "questions": params.get("questions"),
                }
            else:
                continue
            entries.append(
                {
                    "block_id": block_id,
                    "kind": kind,
                    "payload": payload,
                }
            )
    for entry in entries:
        entry["payload_sha256"] = canonical_hash(entry.pop("payload"))
    return entries


def verify_normalized(normalized: dict[str, Any], lock: dict[str, Any]) -> list[str]:
    expected = lock_entries(normalized)
    errors = []
    if lock.get("payload_values_stored") is not False:
        errors.append("lock must not store payload values")
    if lock.get("source_content_sha256") != canonical_hash(expected):
        errors.append("source content hash mismatch")
    if lock.get("entries") != expected:
        errors.append("normalized content does not match lock entries")
    return errors


def verify_candidate(candidate: Path, normalized: dict[str, Any], lock: dict[str, Any]) -> list[str]:
    errors = verify_normalized(normalized, lock)
    expected = lock_entries(normalized)
    heading_ids = [entry["block_id"] for entry in expected if entry["kind"] == "heading"]
    actual = candidate_entries(candidate, heading_ids)
    expected_projection = [
        {
            "block_id": entry["block_id"],
            "kind": entry["kind"],
            "source_order": entry["source_order"],
            "payload_sha256": entry["payload_sha256"],
        }
        for entry in expected
    ]
    actual_projection = [
        {
            "block_id": entry["block_id"],
            "kind": entry["kind"],
            "payload_sha256": entry["payload_sha256"],
        }
        for entry in actual
    ]
    expected_without_order = [
        {
            "block_id": entry["block_id"],
            "kind": entry["kind"],
            "payload_sha256": entry["payload_sha256"],
        }
        for entry in expected
    ]
    if actual_projection != expected_without_order:
        errors.append("candidate semantic projection differs from content lock")
    if len(actual) != len(expected):
        errors.append("candidate block count differs from content lock")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create")
    create.add_argument("normalized")
    create.add_argument("out")

    verify = sub.add_parser("verify")
    verify.add_argument("normalized")
    verify.add_argument("lock")

    candidate = sub.add_parser("verify-candidate")
    candidate.add_argument("candidate")
    candidate.add_argument("normalized")
    candidate.add_argument("lock")
    args = parser.parse_args()

    if args.command == "create":
        normalized = load(Path(args.normalized))
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(
            json.dumps(lock_document(normalized), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"CONTENT_LOCK_WRITTEN={args.out}")
        return

    normalized = load(Path(args.normalized))
    lock = load(Path(args.lock))
    errors = (
        verify_normalized(normalized, lock)
        if args.command == "verify"
        else verify_candidate(Path(args.candidate), normalized, lock)
    )
    if errors:
        print("CONTENT_LOCK_MISMATCH")
        for error in errors:
            print(error)
        raise SystemExit(2)
    print("CONTENT_LOCK_PASS")


if __name__ == "__main__":
    main()
