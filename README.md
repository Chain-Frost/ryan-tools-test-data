# ryan-tools test data

Public original RORBWin 6.45 batch/CSV/report/storm reader fixtures and their
hash manifest are available in
[the 490-event reader example](RORB/6.45-490-event-reader-example/README.md).

This repository contains the large test datasets used by
[`Chain-Frost/ryan-tools`](https://github.com/Chain-Frost/ryan-tools).

It is consumed as a Git submodule at the only supported location:

```text
ryan-tools/tests/test_data
```

Clone the parent repository, then initialise only this required test-data submodule:

```bash
git clone https://github.com/Chain-Frost/ryan-tools.git
cd ryan-tools
git submodule update --init tests/test_data
```

For an existing parent checkout:

```bash
git submodule update --init tests/test_data
```

Do not use recursive submodule checkout: the parent repository's `unsorted` submodule is explicitly excluded from automated inspection and validation. Initialise any additional resources separately when needed.

## Updating test data

Git normally checks out submodules at a detached commit. Before changing test
data, enter this repository, switch to its tracked `main` branch, and update it:

```bash
cd tests/test_data
git switch main
git pull --ff-only
```

After adding or changing test data, commit and push it from this repository:

```bash
git add .
git commit -m "Update test data"
git push
```

The parent `ryan-tools` repository must then record the new submodule commit:

```bash
cd ../..
git add tests/test_data
git commit -m "Update test-data submodule"
git push
```

If `git submodule update` detaches the test-data checkout again later, run
`git switch main` before making the next update.

## Which tests need the data?

The [Ryan Tools test configuration](https://github.com/Chain-Frost/ryan-tools/blob/main/tests/conftest.py)
checks the required paths before collection when pytest runs with
`--require-test-data`. Hosted integration runs use this option. A focused test
that uses only synthetic inputs can run without the submodule. Tests requesting
`project_test_data` or `raster_test_data` still check the requested files when
the fixture is used.

From the parent checkout, verify the fixture paths without running a model:

```bash
python -m pytest tests/repo_scripts/test_check_work_register.py --require-test-data --collect-only -q
```

The specialist packages maintain their own tests. For Ryan Tools integration
tests, use the data commit recorded in the parent checkout so results can be
reproduced.

Small synthetic raster fixtures used by the GDAL, raster, and TUFLOW utilities
live under [`raster`](raster/README.md). Regenerate them with
`python generate_raster_fixtures.py`.

Historical branches under `archive/` preserve test-data changes that were not reachable from the source
repository's `main` branch. XLSX files were intentionally removed from all history during extraction.

Original BoM extent grids and an ARR point response for spatial IFD testing
are documented in [the northern NSW reference fixture](hydrology/spatial-ifd-nsw-2026-12-01/README.md).
