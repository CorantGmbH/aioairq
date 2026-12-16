[![PyPI pyversions](https://img.shields.io/pypi/pyversions/aioairq.svg)](https://pypi.org/project/aioairq/0.3.0/)
[![PyPI downloads](https://pepy.tech/badge/aioairq)](https://pypi.org/project/aioairq/0.3.0/)
[![PyPI version](https://img.shields.io/pypi/v/aioairq)](https://pypi.org/project/aioairq/)
[![license](https://img.shields.io/github/license/CorantGmbH/aioairq)](https://github.com/CorantGmbH/aioairq/blob/main/LICENSE)
[![Tests](https://img.shields.io/github/actions/workflow/status/CorantGmbH/aioairq/tests.yml?label=Tests)](https://github.com/CorantGmbH/aioairq/actions)
# PyPI package `aioairq`

Python library for asynchronous data access to local air-Q devices.

## Retrieve data from air-Q

At its present state, `AirQ` requires an `aiohttp` session to be provided by the user:

```python
import asyncio
import aiohttp
from aioairq import AirQ

# The address can be an IP, an mDNS hostname, or the short device ID
# (the 5-char hex string printed on the device, e.g. "123ab").
# Use AirQ.connect() to auto-resolve a device ID to its mDNS name.
ADDRESS = "123ab"
PASSWORD = "airqsetup"

async def main():
    async with aiohttp.ClientSession() as session:
        airq = await AirQ.connect(ADDRESS, PASSWORD, session)

        config = await airq.config
        print(f"Available sensors: {config['sensors']}")

        data = await airq.data
        print(f"Momentary data: {data}")

asyncio.run(main())
```

> **Note on mDNS:** `AirQ.connect()` resolves a device ID to `<id>_air-q.local`
> via mDNS. This requires multicast DNS support on your network (Avahi on Linux,
> Bonjour on macOS). Some routers block mDNS traffic — if connecting by device ID
> fails, use the device's IP address directly. You can also look up the hostname
> your router assigns to the device (often `<id>_air-q` without `.local`) via
> your router's admin UI or `nslookup <id>_air-q <router-ip>`.

## SPS30 particle counts

For an SPS30, the default normalized `get_latest_data()` response exposes
`cnt0_3`, `cnt0_5`, `cnt1` and `cnt2_5` in particles per 100 mL, from the
indicated lower threshold up to 10 µm. The SPS30 does not provide equivalent
counts above 5 or 10 µm, and the library does not estimate them. A difference
between two cumulative counts is returned as a scalar even with
`return_uncertainties=True`. If the device supplies an uncertainty for the
total, `cnt0_3` retains it in particles per 100 mL. By default negative
cumulative values and negative differences are clipped to zero.

The normalized SPS30 response no longer includes `cnt4` or `cnt10`.
Consumers of those keys can still read the cumulative device values as
`cnt4_SPS30` and `cnt10_SPS30` using the original-key options below.
Existing SPS30 time series may show a step at upgrade where the normalized
keys change units and size ranges. Interpret earlier samples using the units
and ranges in effect when they were recorded.

Plantower counts and particulate mass values are unchanged. To read the original
cumulative SPS30 counts in particles/cm³, keep the original keys with
`get_latest_data(return_original_keys=True)` or read `get("data")` or
`get("average")` directly.

## Download historical data

The air-Q stores measurement data on its SD card. You can browse and download this data:

```python
import asyncio
import aiohttp
from aioairq import AirQ

ADDRESS = "123ab_air-q.local"
PASSWORD = "airqsetup"

async def main():
    async with aiohttp.ClientSession() as session:
        airq = AirQ(ADDRESS, PASSWORD, session)

        # Browse the directory structure (year/month/day/timestamp)
        years = await airq.get_historical_files_list()
        days = await airq.get_historical_files_list("2024/5")
        files = await airq.get_historical_files_list("2024/5/12")

        # Download a file (compressed by default, ~1/5 the size)
        data = await airq.get_historical_file("2024/5/12/1715000000")

        # Or download uncompressed
        data = await airq.get_historical_file("2024/5/12/1715000000", compressed=False)

asyncio.run(main())
```

## Logging
Since version 0.4.4, `aioairq` supports a very verbose logging at the `DEBUG` level, especially in `AirQ.get_latest_data` method, which can cache the previous data and log the difference between the latest and the previous sensor readings. Note that this caching and difference calculation does not happen when the logging is set up to a higher level than `DEBUG`, incurring no additional overhead when not requested.

## Development

Example script for Linux how to run everything.

```sh
# Checkout the repository
git clone https://github.com/CorantGmbH/aioairq
cd aioairq

# Create a virtual environment
#
# We assume that your system has Python in version 3.9 or higher installed
# and accessible via `python3`. 
# - If this command is not found or references an older version, consult your distribution.
# - Depending on the distribution, you may need to install an additional package, e.g. `python3-venv`.
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e .
# Optionally, you may install developmental dependencies
# which include testing, linting/formatting, and pre-commit
pip install -e ".[dev]" # if errors, see below

# You can now create a script (see example above) and run it
vim hello-air-q.py
python hello-air-q.py
```

### Testing

```sh
# If you get an error message about incompatible version, when attempting
# pip install -e ".[dev]", you may try to install the packages separately:
#
# pip install pytest
# pip install pytest-asyncio

# Prepare an environment file
# (You don't want to type your passwords into the shell)
cat <<EOF >.env
export AIRQ_IP=192.168.168.42
export AIRQ_PASS=12345678
export AIRQ_MDNS=abcde_air-q.local
export AIRQ_HOSTNAME=air-q-livingroom
EOF

# Run the tests
source .env
pytest
```

### Contributing

This repository uses [pre-commit](https://pre-commit.com/) primarily to ensure linting and formatting using [Ruff](https://github.com/astral-sh/ruff) (besides codespell and yamlling). If you want to commit changes to this repository, make sure you have `pre-commit` installed (included among the `dev` extras). Then initialise the git hooks by running

```sh
pre-commit install
```

Once successfully installed, `ruff` git hook will be triggered upon `git commit` and it will lint and try to fix the code you are about to commit. Should any changes be made, the commit will be aborted and you will need to address the lints and stage the modified files to your commit before trying again.


### Linting

Ruff's rule list is far less exhaustive than that of `pylint`, so if you want, you can gain additional insight by running `pylint` (not installed as a part of the `dev` extras).

```sh
pip install pylint
pylint aioairq/*.py
```

Once done, you may leave the virtual environment

```sh
deactivate
```

## Publishing to PyPI

Create and publish a GitHub release with a `v` tag that matches the version in
`aioairq/__init__.py`. The [Publish to PyPI workflow](.github/workflows/publish.yml)
builds the wheel and source distribution from that tag and checks both
package versions before uploading with PyPI Trusted Publishing.

Configure the Trusted Publisher on the existing `aioairq` PyPI project with
owner `CorantGmbH`, repository `aioairq`, workflow `publish.yml` and environment
`pypi`. The GitHub environment allows `v*` tags and the `main` branch. For an
existing GitHub release that has yet to reach PyPI, run **Publish to PyPI**
from `main` and enter its release tag. The manual run builds from that tag.
