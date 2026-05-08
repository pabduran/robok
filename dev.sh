#!/usr/bin/env bash
set -e
exec uv run watchfiles --filter python "python main.py" robok/ main.py
