import argparse
import json
import re
import time
from urllib.parse import urlsplit, urlunsplit

import websocket

ANSI = re.compile(rb"\x1b(?:\[[0-?]*[ -/]*[@-~]|[@-Z\\-_])")


def wait_for(terminal, expected, deadline):
    output = bytearray()
    while time.monotonic() < deadline:
        terminal.settimeout(max(0.05, deadline - time.monotonic()))
        frame = terminal.recv()
        if not frame:
            break
        if isinstance(frame, bytes) and frame.startswith(b"0"):
            output.extend(frame[1:])
            if expected in ANSI.sub(b"", output):
                return
            if len(output) > 64_000:
                raise ValueError("Unexpected volume of terminal output")
    raise ValueError(f"Console output is missing {expected.decode()!r}")


def play(url):
    endpoint = urlsplit(url)
    tls = endpoint.scheme == "https"
    ws_url = urlunsplit(("wss" if tls else "ws", endpoint.netloc, "/ws", "", ""))
    origin = f"{endpoint.scheme}://{endpoint.netloc}"
    deadline = time.monotonic() + 30
    terminal = websocket.create_connection(ws_url, timeout=8, origin=origin, subprotocols=["tty"])
    try:
        terminal.send_binary(json.dumps({"AuthToken": "", "columns": 80, "rows": 24}).encode())
        for move in (0, 2, 4, 6):
            wait_for(terminal, b"where to put", deadline)
            terminal.send_binary(f"0{move}\r".encode())
        wait_for(terminal, b"the winner is: CROSS", deadline)
    finally:
        terminal.close(timeout=1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify a game in one isolated ttyd session.")
    parser.add_argument("console_url")
    play(parser.parse_args().console_url)
    print("Console WebSocket smoke game passed")
