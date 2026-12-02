# Timesync
Create minimal network time sync server client. Because the ntp server is too complex for me. This server not examine the exact time only sync the current time.

## Authentication
The server signs every answer with HMAC-SHA256 using a shared password, and the client sets the clock only from a
correctly signed answer to its own (nonce-carrying) request. The server and the command line client read the password
from the `TIMESYNC_PASSWORD` environment variable; um3 reads it from the `timesyncpassword` key of `um.conf`.
An answer arriving later than `MAX_ROUND_TRIP_SECONDS` is rejected, so a delayed (but genuine) answer cannot shift
the clock either.

A captured answer allows an offline dictionary attack on the password, so use a long random one:

    python -c "import secrets; print(secrets.token_urlsafe(32))"

Keep it in a file readable only by the server's user (e.g. a systemd `EnvironmentFile` with mode 0600) instead of
typing it on the command line, where it would end up in the shell history. The server and every desk must be updated
together: the old and the new protocol do not work with each other.
