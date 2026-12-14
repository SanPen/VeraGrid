# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Repository contracts required by the published Python packages."""

from pathlib import Path
import tarfile

from upload_to_pypi import SRC_ROOT, search_text_in_python_files
from veragrid_packaging import build_tar_gz_pkg, check_all_folders_contain_init_py


def test_source_archive_keeps_modules_ending_in_setup(tmp_path: Path) -> None:
    """Keep application modules whose names end in setup in release archives.

    :param tmp_path: Temporary package and output directory.
    :return: None.
    """
    package_dir: Path = tmp_path / "TestArchiveSetupSuffix"
    package_dir.mkdir()
    (package_dir / "setup.py").write_text("", encoding="utf-8")
    (package_dir / "comcosimsetup.py").write_text("", encoding="utf-8")
    build_tar_gz_pkg(pkg_name="TestArchiveSetupSuffix", setup_path=str(package_dir / "setup.py"),
                     version="0.0.0", summary="test", home_page="", author="", email="", license_="",
                     keywords="", classifiers_list=list(), requires_pyhon=">=3.10",
                     description_content_type="text/plain", provides_extra="", long_description="",
                     folder_to_save=str(tmp_path), flatten_package_root=True)
    archive_path: Path = tmp_path / "testarchivesetupsuffix-0.0.0.tar.gz"
    with tarfile.open(archive_path, "r:gz") as archive:
        names: list[str] = archive.getnames()
    assert "testarchivesetupsuffix-0.0.0/comcosimsetup.py" in names
    assert names.count("testarchivesetupsuffix-0.0.0/setup.py") == 1


def test_published_package_release_checks() -> None:
    """Run the release-time source and package-layout checks during pytest.

    :return: None.
    """
    package_rules: tuple[tuple[str, tuple[str, ...]], ...] = (
        ("VeraGrid", ("__pycache__", "icons", "svg")),
        ("VeraGridEngine", ("__pycache__", "data/fmu", "data/native_worker", "VeraGridEngine.egg-info",
                            "Utils/Compiler/build")),
        ("VeraGridServer", ("__pycache__",)),
    )
    forbidden_text: list[str] = list()
    source_root: Path = Path(SRC_ROOT)
    package_rule: tuple[str, tuple[str, ...]]
    package_name: str
    exceptions: tuple[str, ...]
    lab_folder: str = "trunk"
    lab_text: list[str] = list()

    # Keep the published code independent of development modules before building a release.
    forbidden_text.append(f"from {lab_folder}")
    forbidden_text.append(f"import {lab_folder}")
    forbidden_text.append("from tests")
    forbidden_text.append("from matplotlib")
    forbidden_text.append("import matplotlib")
    forbidden_text.append("import tests")
    for package_rule in package_rules:
        package_name = package_rule[0]
        search_text_in_python_files(
            directory=str(source_root / package_name),
            search_terms=forbidden_text,
        )

    # Tests must run without the lab folder: they never import it or open files under it.
    lab_text.append(f"from {lab_folder}")
    lab_text.append(f"import {lab_folder}")
    lab_text.append(f"'{lab_folder}/")
    lab_text.append(f'"{lab_folder}/')
    search_text_in_python_files(
        directory=str(source_root / "tests"),
        search_terms=lab_text,
    )

    # Reuse the package builder's exact initializer checks and resource exclusions.
    for package_rule in package_rules:
        package_name = package_rule[0]
        exceptions = package_rule[1]
        assert check_all_folders_contain_init_py(
            directory=str(source_root / package_name),
            exceptions=exceptions,
        )
