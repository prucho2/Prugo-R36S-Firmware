#!/usr/bin/env bash
set -euo pipefail
rev=4598a3f911a5db88f2579b317db30e7d1064ebec
git init upstream
git -C upstream remote add origin https://github.com/CodeZombie/goodluckOS.git
git -C upstream fetch --depth=1 origin "$rev"
git -C upstream checkout --detach FETCH_HEAD
test "$(git -C upstream rev-parse HEAD)" = "$rev"
git -C upstream submodule update --init --recursive
