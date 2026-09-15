#!/bin/bash
cd backend
PYENV_VERSION=3.10.20 pip install -r requirements.txt pytest httpx flake8
PYENV_VERSION=3.10.20 python -m pytest tests/
