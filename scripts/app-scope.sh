#!/bin/sh
# Start an app outside the login session's scope, which is reserved for the desktop's own tools.
exec systemd-run --user --scope --quiet --collect --slice=app.slice -- "$@"
