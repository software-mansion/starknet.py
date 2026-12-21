import os
import shutil
import subprocess
import sys

import pytest

PACKAGE_NAME = "starknet_py"


def _import_in_isolation(module_name):
    # Import the module as if it were the first `starknet_py` import in a fresh
    # interpreter (which is what users hit). Each import runs in its own process:
    # clearing `sys.modules` and re-importing in one process kept old copies of
    # the package in memory, so the check got slower and slower and timed out on CI.
    # A separate process also makes the result independent of the order of files,
    # and catches cycles that only break when entered from one specific module.
    result = subprocess.run(
        [sys.executable, "-c", f"import {module_name}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise ImportError(result.stderr)


def _module_names():
    names = []
    for path, _, files in os.walk(PACKAGE_NAME):
        py_files = [f for f in files if f.endswith(".py")]
        for file in py_files:
            file_path = os.path.join(path, file)
            relative_path = os.path.relpath(file_path, PACKAGE_NAME)
            module_path_no_ext = relative_path.removesuffix(".py")

            # Handle __init__.py files specially
            if module_path_no_ext.endswith("__init__"):
                module_path_no_init = module_path_no_ext.removesuffix(
                    "__init__"
                ).rstrip(os.sep)

                # Top-level __init__.py gives empty module path
                if not module_path_no_init:
                    module_name = PACKAGE_NAME
                else:
                    dotted_module_path = module_path_no_init.replace(os.sep, ".")
                    module_name = f"{PACKAGE_NAME}.{dotted_module_path}"
            else:
                dotted_module_path = module_path_no_ext.replace(os.sep, ".")
                module_name = f"{PACKAGE_NAME}.{dotted_module_path}"

            names.append(module_name)
    return names


def assert_no_circular_imports():
    for module_name in _module_names():
        _import_in_isolation(module_name)


def test_circular_imports_absent():
    assert_no_circular_imports()


def _run_circular_import_test(module_name, import_a, import_b):
    module_path = os.path.join(PACKAGE_NAME, module_name)
    os.makedirs(module_path, exist_ok=True)
    try:
        with open(os.path.join(module_path, "__init__.py"), "w") as f:
            f.write("")
        with open(os.path.join(module_path, "file_a.py"), "w") as f:
            f.write(f"{import_a}\nclass A:\n    pass\n")
        with open(os.path.join(module_path, "file_b.py"), "w") as f:
            f.write(f"{import_b}\nclass B:\n    pass\n")
        error_regex = (
            rf"(?:"
            rf"cannot import name 'A' from partially initialized module '{PACKAGE_NAME}.{module_name}.file_a' \(.*{PACKAGE_NAME}[\\/]+{module_name}[\\/]+file_a\.py\)"
            rf"|"
            rf"cannot import name 'B' from partially initialized module '{PACKAGE_NAME}.{module_name}.file_b' \(.*{PACKAGE_NAME}[\\/]+{module_name}[\\/]+file_b\.py\)"
            rf")"
        )
        cyclic_module = f"{PACKAGE_NAME}.{module_name}.file_a"
        assert cyclic_module in _module_names()
        with pytest.raises(ImportError, match=error_regex):
            _import_in_isolation(cyclic_module)
    finally:
        # Clean up temporary files
        if os.path.exists(module_path):
            shutil.rmtree(module_path)
        sys.modules.pop(f"{PACKAGE_NAME}.{module_name}.file_a", None)
        sys.modules.pop(f"{PACKAGE_NAME}.{module_name}.file_b", None)
        sys.modules.pop(f"{PACKAGE_NAME}.{module_name}", None)


def test_circular_imports_present():
    _run_circular_import_test(
        "module_x",
        f"from {PACKAGE_NAME}.module_x.file_b import B",
        f"from {PACKAGE_NAME}.module_x.file_a import A",
    )


def test_circular_imports_present_with_relative_imports():
    # This test verifies that circular import detection works correctly when the problematic modules use
    # relative imports (e.g., `from .file_b import B`) rather than
    # absolute imports (e.g., `from starknet_py.module.file_b import B`),
    # which was tested in the previous test case.

    _run_circular_import_test(
        "module_y",
        "from .file_b import B",
        "from .file_a import A",
    )
