#!/usr/bin/env python3
"""One-command verification after syncing with upstream ComebackGooglePinyinInput."""

from __future__ import annotations

import argparse
import py_compile
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_APP_ID = "com.google.android.inputmethod.pinyin.compat.tplus"

APP_ID_TARGETS = (
    ("scripts/apply_patches.py", f'FORMAL_APPLICATION_ID = "{EXPECTED_APP_ID}"'),
    ("scripts/build_modern_settings_host.py", f'formal_application_id = "{EXPECTED_APP_ID}"'),
    ("scripts/prepare_compose_host_manifest.py", f'FORMAL_APPLICATION_ID = "{EXPECTED_APP_ID}"'),
    ("scripts/verify_modern_settings_runtime.py", f'formal_application_id = "{EXPECTED_APP_ID}"'),
    (".github/workflows/build-release.yml", f"FORMAL_APPLICATION_ID: {EXPECTED_APP_ID}"),
)

STATIC_GATES = (
    ("scripts/generate_stroke_filter_data.py", "--check"),
    ("scripts/verify_tplus.py",),
    ("scripts/verify_stroke_filter.py",),
    ("scripts/verify_modern_settings_runtime.py", "--project", "modern-settings"),
    ("scripts/verify_chinese_copywriting.py",),
    ("scripts/verify_comment_language.py",),
    ("scripts/verify_generated_sources.py",),
    ("scripts/verify_release_notes.py",),
    ("scripts/verify_quick_bar_entries.py",),
    ("scripts/verify_floating_exclusion.py",),
    ("scripts/verify_theme_slot_initialization.py",),
)


def check_downstream_invariants() -> None:
    for relative, needle in APP_ID_TARGETS:
        text = (ROOT / relative).read_text(encoding="utf-8")
        if needle not in text:
            raise RuntimeError(f"Expected {needle!r} in {relative}")

    version_props = (ROOT / "version.properties").read_text(encoding="utf-8")
    if "SIGNING_MODE=legacy" not in version_props:
        raise RuntimeError(
            "version.properties must keep SIGNING_MODE=legacy for personal single-key builds"
        )
    if "TPLUS_VERSION=" not in version_props:
        raise RuntimeError(
            "version.properties must define TPLUS_VERSION for v<VERSION_NAME>_tplus<TPLUS_VERSION> tags"
        )

    apply_script = (ROOT / "scripts/apply_patches.py").read_text(encoding="utf-8")
    for token in (
        "from tplus_patches import apply_tplus_patches",
        "apply_tplus_patches(decoded)",
    ):
        if token not in apply_script:
            raise RuntimeError(f"scripts/apply_patches.py is missing T+ hook: {token}")

    for script in ("scripts/apply_patches.py", "scripts/tplus_patches.py"):
        py_compile.compile(str(ROOT / script), doraise=True)

    print("OK: downstream T+ package ID, signing mode, and patch module hooks intact")


def check_header_toggle_sources() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import verify_simplified_traditional_header_toggle as header_toggle

    if "keyboard_zh_cn_pinyin_tplus.xml" not in header_toggle.CHINESE_KEYBOARDS:
        raise RuntimeError("keyboard_zh_cn_pinyin_tplus.xml missing from CHINESE_KEYBOARDS")
    header_toggle.verify_sources()
    print("OK: simplified/traditional header toggle sources verified")


def check_upstream_keyboard_changes(diff_range: str) -> None:
    result = subprocess.run(
        [
            "git",
            "diff",
            diff_range,
            "-G",
            r"keyboard_zh_cn_pinyin_|processors_zh_cn_pinyin_",
            "--stat",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    output = result.stdout.strip()
    if output:
        print(
            f"NOTICE: upstream range {diff_range} touched Chinese keyboard/processor hooks; "
            "review whether T+ needs the same wiring:"
        )
        print(output)
    else:
        print(
            f"OK: upstream range {diff_range} added no new per-keyboard Chinese hooks"
        )


def run_static_gates() -> None:
    for gate in STATIC_GATES:
        print(f"+ python {' '.join(gate)}", flush=True)
        subprocess.run([sys.executable, *gate], cwd=ROOT, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-upstream-diff",
        metavar="RANGE",
        help="optional git diff range (e.g. OLD_SHA..upstream/master) to scan for new Chinese keyboard hooks",
    )
    args = parser.parse_args()

    check_downstream_invariants()
    check_header_toggle_sources()
    run_static_gates()
    if args.check_upstream_diff:
        check_upstream_keyboard_changes(args.check_upstream_diff)
    print("T+ upstream sync verification passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
