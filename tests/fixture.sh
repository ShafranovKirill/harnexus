#!/usr/bin/env bash
set -eu
dir=${NEXUS_ROOT:?}/fixture
case $1 in
 git)
    mkdir "$dir"
    cd "$dir"
    git init -q -b main
    echo before > edited; echo old > deleted
    git add edited deleted
    git -c user.name=test -c user.email=test@example.invalid commit -qm base
    echo after > edited; rm deleted; echo new > added ;;
 fail) printf 'def test_invoice():\n    assert 17 + 5 == 23\n' > "$dir/test_invoice.py" ;;
 log) cp "$(dirname "$0")/stream.py" "$dir/" ;;
 *) exit 2 ;;
esac
