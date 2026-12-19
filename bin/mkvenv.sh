#!/usr/bin/env bash

sudo apt install python3-full python3-venv

python3 -m venv .venv

source .venv/bin/activate

python -m pip install --upgrade pip

pip install --require-hashes -r requirements-test.txt

pip install --require-hashes -r src/requirements.txt
