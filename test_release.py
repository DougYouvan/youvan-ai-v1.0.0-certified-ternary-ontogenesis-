#!/usr/bin/env python3
"""Integration and mutation-rejection tests for v1.0.0."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True

from independent_verifier import verify
from seed_transport import RELEASE, run


def write_json(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def refresh_run_manifest(results: Path, changed_filename: str) -> None:
    manifest_path = results / "RUN_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    path = results / changed_filename
    manifest["release"] = RELEASE
    manifest["files"][changed_filename] = {
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }
    write_json(manifest_path, manifest)


def mutate_json(results: Path, filename: str, mutator) -> None:
    path = results / filename
    payload = json.loads(path.read_text(encoding="utf-8"))
    mutator(payload)
    write_json(path, payload)
    refresh_run_manifest(results, filename)


with TemporaryDirectory() as tmp:
    root = Path(tmp)
    pristine = root / "pristine"
    result = run(pristine)
    assert result["closure"]["complete_binary_atlas"]
    assert result["group"]["group_law_count"] == 3
    assert result["group"]["selected_coordinate_representative"]["table"] == "012/120/201"
    assert result["transport"]["fiber_sizes"] == {"0": 9, "1": 9, "2": 9}
    assert result["transport"]["morphisms"] == 81
    assert result["transport"]["kernel"]["second_basis_vector"] == [0, 1, 2]
    assert result["bridge"]["primary_seed_residue"] == [1, 2, 0]
    verify(pristine, lineage=True)

    mutations = [
        (
            "group depth",
            "RESULT_SEED_DERIVED_TERNARY_GROUP.json",
            lambda x: x["all_group_laws"][0].__setitem__("seed_depth", 1),
        ),
        (
            "embedded lineage",
            "RESULT_SEED_DERIVED_TERNARY_GROUP.json",
            lambda x: x["selected_coordinate_representative"]["lineage_record"].__setitem__("kind", "projection_x"),
        ),
        (
            "kernel basis",
            "RESULT_TERNARY_FIBER_TRANSPORT_GROUPOID.json",
            lambda x: x["kernel"].__setitem__("second_basis_vector", [0, 0, 0]),
        ),
        (
            "coordinate certificate",
            "RESULT_TERNARY_FIBER_TRANSPORT_GROUPOID.json",
            lambda x: x["kernel"].__setitem__("basis_coordinate_certificate", []),
        ),
        (
            "torsor elements",
            "RESULT_TERNARY_FIBER_TRANSPORT_GROUPOID.json",
            lambda x: x["fibers_as_kernel_torsors"]["0"].__setitem__("elements", []),
        ),
        (
            "presented groupoid",
            "RESULT_TERNARY_FIBER_TRANSPORT_GROUPOID.json",
            lambda x: x["ordinary_groupoid_equivalence"].__setitem__("automorphism_group_at_each_object", "C9"),
        ),
        (
            "inherited exact-six depth",
            "RESULT_EXACT6_CLASSIFICATION.json",
            lambda x: x["records"][0].__setitem__("seed_depth", 0),
        ),
        (
            "bridge multiplicity",
            "RESULT_ROW_CODE_MOD3_BRIDGE.json",
            lambda x: x.__setitem__("reversible_multiplicity_per_residue", 999),
        ),
    ]

    for index, (label, filename, mutator) in enumerate(mutations):
        altered = root / f"mutation_{index}"
        shutil.copytree(pristine, altered)
        mutate_json(altered, filename, mutator)
        try:
            verify(altered, lineage=False)
        except AssertionError:
            pass
        else:
            raise AssertionError(f"independent verifier accepted mutation: {label}")

    # Corrupt one arbitrary lineage witness not embedded in a theorem result.
    # Compact mode checks its minimum depth but intentionally does not replay its
    # composition; full mode must reject the refreshed, internally hashed file.
    full_lineage_mutation = root / "mutation_full_lineage"
    shutil.copytree(pristine, full_lineage_mutation)

    def corrupt_non_theorem_lineage(payload: dict) -> None:
        embedded_tables = {
            item["table"].replace("/", "")
            for item in result["group"]["all_group_laws"]
        }
        embedded_tables.update({
            result["group"]["selected_coordinate_representative"]["table"].replace("/", ""),
            result["group"]["derived_constant_zero_table"]["table"].replace("/", ""),
            result["group"]["derived_inverse_of_first_argument_table"]["table"].replace("/", ""),
        })
        for item in payload["records"]:
            if item["table"] not in embedded_tables and item["kind"] == "seed_compose":
                item["kind"] = "corrupted_seed_compose"
                return
        raise AssertionError("no non-theorem seed-compose lineage record found")

    mutate_json(
        full_lineage_mutation,
        "BINARY_ATLAS_LINEAGE_CERTIFICATE.json",
        corrupt_non_theorem_lineage,
    )
    try:
        verify(full_lineage_mutation, lineage=True)
    except AssertionError:
        pass
    else:
        raise AssertionError("independent verifier accepted a corrupted non-theorem lineage witness")

    # A refreshed manifest cannot legitimize an unlisted file or directory.
    extra_file = root / "extra_file"
    shutil.copytree(pristine, extra_file)
    (extra_file / "ROGUE.txt").write_text("rogue\n", encoding="utf-8")
    try:
        verify(extra_file, lineage=False)
    except AssertionError:
        pass
    else:
        raise AssertionError("independent verifier accepted an unmanifested file")

    extra_dir = root / "extra_dir"
    shutil.copytree(pristine, extra_dir)
    (extra_dir / "UNMANIFESTED").mkdir()
    (extra_dir / "UNMANIFESTED" / "rogue.txt").write_text("rogue\n", encoding="utf-8")
    try:
        verify(extra_dir, lineage=False)
    except AssertionError:
        pass
    else:
        raise AssertionError("independent verifier accepted an unmanifested directory")

    # The engine must not merge a certified run into a nonempty directory.
    nonempty = root / "nonempty_output"
    nonempty.mkdir()
    (nonempty / "stale.txt").write_text("stale\n", encoding="utf-8")
    try:
        run(nonempty)
    except ValueError:
        pass
    else:
        raise AssertionError("engine accepted a nonempty output directory")

    # The removed uncertified CLI path must be rejected by argparse.
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("seed_transport.py")), "--no-lineage"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if proc.returncode == 0:
        raise AssertionError("removed --no-lineage option was still accepted")

print("release test, 8 result mutations, 1 full-lineage mutation, and 4 release-hardening rejections: PASS")
