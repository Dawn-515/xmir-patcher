#!/usr/bin/env bash

set -e

if [ ! -f "./src/xmir_patcher/gateway.py" ]; then
	echo "ERROR: XMiR: Current working directory not correct!"
	exit 1
fi

export PYTHONUNBUFFERED=TRUE

# preferred path: uv (manages venv + deps + project install from pyproject.toml)
if command -v uv > /dev/null 2>&1 ; then
	if [ "$1" = "" ]; then
		exec uv run xmir-patcher
	fi
	MOD="${1%.py}"
	shift
	exec uv run python -m "xmir_patcher.$MOD" "$@"
fi

# fallback path: plain python3 + venv + pip
PY3_PATH=`which python3`
if [ ! -e "$PY3_PATH" ]; then
	echo "ERROR: XMiR: python3 binary not found!"
	exit 1
fi

if [ ! -e "$VIRTUAL_ENV" ] || ! type deactivate &> /dev/null ; then
	python3 -m venv venv
	if [ ! -e "./venv/bin/activate" ]; then
		echo "ERROR: XMiR: python3 venv not initialized!"
		exit 1
	fi
	source ./venv/bin/activate
	PY3_PATH=`which python3`
	if [ ! -e "$PY3_PATH" ]; then
		echo "ERROR: XMiR: python3 venv binary not found!"
		deactivate
		exit 1
	fi
fi
if [ ! -e "$VIRTUAL_ENV" ] || ! type deactivate &> /dev/null ; then
	echo "ERROR: XMiR: python3 venv cannot activate!"
	exit 1
fi

if ! python3 -c "import xmir_patcher" > /dev/null 2>&1 ; then
	python3 -m pip install -e .
fi

if [ "$1" = "" ]; then
	python3 -m xmir_patcher.menu
else
	MOD="${1%.py}"
	shift
	python3 -m "xmir_patcher.$MOD" "$@"
fi

#deactivate
