# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import sys
from pathlib import Path
from sphinx.cmd.build import build_main

doc_dir = Path(__file__).resolve().parent
build_dir = doc_dir / 'build'
confdir = str(doc_dir)
# doctreedir = os.path.abspath('../src/VeraGrid')
builder = 'html'

# Call the build_main function
status = build_main(
    [
        '-b', builder,  # Specify the builder
        '-d', str(build_dir / builder / 'doctrees'),  # Directory for doctrees (you can change this)
        *sys.argv[1:],  # Sphinx options, including -E for a full rebuild.
        confdir,
        str(build_dir / builder),  # Output directory for generated documentation
    ]
)

# Check the status of the build
if status != 0:
    print(f"Documentation build failed with status code {status}")
else:
    print("Documentation build successful")
sys.exit(status)
