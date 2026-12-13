#!/usr/bin/env python3
"""Test for laya_feedback shrink guard."""

import hashlib
import subprocess
import sys
import shutil

LEDGER_PATH = "/home/euphoria/ayar/data/laya/feedback.jsonl"


def get_ledger_md5():
    with open(LEDGER_PATH, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def get_ledger_rows():
    with open(LEDGER_PATH, "r") as f:
        return [l.strip() for l in f if l.strip()]


def run_verdict(row_id):
    result = subprocess.run(
        [
            "python3",
            "/home/euphoria/ayar/ops/laya_feedback.py",
            "verdict",
            "--id",
            row_id,
            "--answer",
            "not now",
            "--decided-by",
            "test",
            "--laya",
            "not now",
            "--direction",
            "inbound",
            "--folder",
            "INBOX",
            "--message-id",
            "guard-test@test.com",
            "--from-addr",
            "a@b.com",
            "--subject",
            "guard test",
            "--uid",
            "guard001",
        ],
        capture_output=True,
        text=True,
            )
    return result.returncode, result.stdout, result.stderr


def main():
    print("=" * 60)
    print("Laya Feedback Shrink Guard Test")
    print("=" * 60)

    # Step 1: Record current state
    original_md5 = get_ledger_md5()
    original_rows = get_ledger_rows()
    original_count = len(original_rows)
    print("\n1. Current ledger state: %d rows, MD5=%s" % (original_count, original_md5))

    # Step 2: Test verdict on row that triggers shrink guard
    # Row d6fd1bfee6b5 is known to trigger the shrink guard
    test_row_id = "d6fd1bfee6b5"
    print("\n2. Testing verdict on row ID: %s" % test_row_id)

    exit_code, stdout, stderr = run_verdict(test_row_id)

    print("   Exit code: %d" % exit_code)
    stdout_line = stdout.strip()
    print("   stdout: %s" % stdout_line)
    if stderr:
        print("   stderr: %s" % stderr.strip())

    # Step 3: Verify the guard refused the write
    refused = exit_code != 0
    print("   Guard refused: %s" % refused)

    # Step 4: Verify the ledger is unchanged (byte-identical)
    new_md5 = get_ledger_md5()
    new_count = len(get_ledger_rows())
    md5_unchanged = new_md5 == original_md5
    count_unchanged = new_count == original_count

    print("\n3. Ledger after test: %d rows, MD5=%s" % (new_count, new_md5))
    print("   Original: %d rows, MD5=%s" % (original_count, original_md5))
    print("   MD5 unchanged: %s" % md5_unchanged)
    print("   Row count unchanged: %s" % count_unchanged)

    if md5_unchanged and count_unchanged:
        print("   Ledger is byte-identical after the refused write - PASS")
    else:
        print("   Ledger was modified despite guard failure - FAIL")

    # Step 5: Summary
    passed = refused and md5_unchanged and count_unchanged
    result_str = "PASS" if passed else "FAIL"
    print("\n4. %s: Shrink guard test" % result_str)

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())