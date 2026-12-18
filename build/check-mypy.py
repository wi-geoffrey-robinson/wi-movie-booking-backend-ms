#!/usr/bin/env python3
"""
Mypy static type checking script for Jenkins pipeline.
Checks only changed Python files compared to master branch.
"""

import subprocess
import sys


def run_command(
    command: str, capture_output: bool = True
) -> tuple[bool, str | None]:
    """Run a shell command and return (success, output)."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=capture_output,
            text=True,
            check=True,
        )
        return True, result.stdout.strip() if capture_output else None
    except subprocess.CalledProcessError as e:
        if capture_output:
            print(f"Command failed: {e}")
            if e.stderr:
                print(f"Error output: {e.stderr}")
        else:
            print(f"Command failed: {command}")
            print(f"Return code: {e.returncode}")
        return False, None


def main() -> int:
    print("Starting mypy static type checking...")

    # Get list of changed Python files compared to master
    success, changed_files = run_command(
        'git diff --name-only origin/master...HEAD | grep "\\.py$" | tr "\n" " "'
    )

    if not success or not changed_files:
        print(
            "No Python files changed compared to master, skipping mypy check"
        )
        return 0

    print(f"Changed Python files: {changed_files}")

    # Install mypy if not available
    print("Installing mypy and dependencies...")
    install_success, _ = run_command(
        'python3 -m pip install "mypy==1.10.0" typing-extensions',
        capture_output=False,
    )

    if not install_success:
        print("Failed to install mypy dependencies")
        return 1

    # Run mypy on changed files
    changed_files_list = [
        f.strip() for f in changed_files.split(" ") if f.strip()
    ]

    if changed_files_list:
        print(f"Running mypy on {len(changed_files_list)} files...")
        mypy_command = f'python3 -m mypy --pretty --show-error-codes --ignore-missing-imports {" ".join(changed_files_list)}'

        mypy_success, _ = run_command(mypy_command, capture_output=False)

        if not mypy_success:
            print("Mypy check failed")
            return 1

        print("Mypy check completed successfully")
    else:
        print("No valid Python files to check")

    return 0


if __name__ == "__main__":
    sys.exit(main())
