"""Stream file-backed command output without waiting for inherited pipe handles."""

import pathlib
import subprocess
import sys
import time


def main() -> int:
    if len(sys.argv) < 3:
        raise SystemExit("usage: capture-native-command.py LOG COMMAND [ARG ...]")

    log_path = pathlib.Path(sys.argv[1])
    with log_path.open("wb") as output:
        process = subprocess.Popen(
            sys.argv[2:],
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            close_fds=True,
        )
        with log_path.open("rb") as reader:
            while process.poll() is None:
                chunk = reader.read(64 * 1024)
                if chunk:
                    sys.stdout.buffer.write(chunk)
                    sys.stdout.buffer.flush()
                else:
                    time.sleep(0.1)
            # Drain the bytes present when the command exits. A descendant holding
            # the file cannot keep this capture alive by retaining a pipe writer.
            remaining = log_path.stat().st_size - reader.tell()
            while remaining > 0:
                chunk = reader.read(min(remaining, 64 * 1024))
                if not chunk:
                    break
                sys.stdout.buffer.write(chunk)
                remaining -= len(chunk)
            sys.stdout.buffer.flush()
    return process.returncode


if __name__ == "__main__":
    raise SystemExit(main())
