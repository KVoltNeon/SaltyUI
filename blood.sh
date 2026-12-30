#!/bin/sh
set -eu
. "$(dirname "$0")/.envrc"
exec "${SALTY_BLOOD:-blood}" "$@"
