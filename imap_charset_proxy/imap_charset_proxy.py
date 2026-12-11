#!/usr/bin/env python3
"""
Minimal IMAP proxy that strips the optional 'CHARSET <x>' token from
SEARCH / UID SEARCH commands before forwarding them upstream.

Background: the Tobit David.fx "Mail Access Server" answers any SEARCH that
carries a CHARSET argument with an empty result list ('* SEARCH') even though
messages exist. Plain 'SEARCH ALL' / 'UID SEARCH ALL' work fine. Paperless-ngx
(via imap_tools) always sends 'CHARSET <charset>', so its searches come back
empty. This proxy removes that token so David's SEARCH works again.

Everything else (LOGIN, SELECT, FETCH, STORE, responses, message bodies) is
relayed byte-for-byte unchanged. Only client->server SEARCH command *lines*
are rewritten.

Config, in order of precedence:
  1. Home Assistant add-on options in /data/options.json
  2. environment variables
  3. built-in defaults
Keys: upstream_host, upstream_port, listen_port, log_rewrites
"""
import os
import re
import socket
import threading
import sys
import time


def _ha_options():
    """When running as a Home Assistant add-on, options live in /data/options.json."""
    try:
        import json
        with open("/data/options.json") as fh:
            return json.load(fh)
    except Exception:
        return {}

_OPT = _ha_options()

def _cfg(opt_key, env_key, default):
    if _OPT.get(opt_key) not in (None, ""):
        return _OPT[opt_key]
    return os.environ.get(env_key, default)

LISTEN_HOST   = os.environ.get("LISTEN_HOST", "0.0.0.0")
LISTEN_PORT   = int(_cfg("listen_port",   "LISTEN_PORT",   "1143"))
UPSTREAM_HOST = str(_cfg("upstream_host", "UPSTREAM_HOST", "192.168.93.1"))
UPSTREAM_PORT = int(_cfg("upstream_port", "UPSTREAM_PORT", "143"))
LOG_REWRITES  = str(_cfg("log_rewrites",  "LOG_REWRITES",  "1")) in ("1", "true", "True", True)

# Matches a command line:  <tag> [UID ]SEARCH ...
SEARCH_CMD_RE = re.compile(rb"^(\S+)\s+(UID\s+)?SEARCH\b", re.IGNORECASE)
# Matches the optional charset token:  CHARSET <atom|"quoted">
CHARSET_RE = re.compile(rb'\s+CHARSET\s+(?:"[^"]*"|\S+)', re.IGNORECASE)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, file=sys.stderr, flush=True)


def rewrite_line(line: bytes) -> bytes:
    """Strip CHARSET <x> from a single SEARCH/UID SEARCH command line.
    `line` includes its trailing CRLF. Non-SEARCH lines are returned as-is."""
    m = re.match(rb"^(.*?)(\r\n|\n|)$", line, re.DOTALL)
    body, eol = m.group(1), m.group(2)
    if not SEARCH_CMD_RE.match(body):
        return line
    new_body, n = CHARSET_RE.subn(b"", body)
    if n and LOG_REWRITES:
        log("rewrite:", body.decode("latin1"), "->", new_body.decode("latin1"))
    return new_body + eol


def client_to_upstream(csock, usock):
    """Read from client, rewrite SEARCH lines, forward to upstream.
    Buffers until a full CRLF-terminated line is available; partial data is held."""
    buf = b""
    try:
        while True:
            data = csock.recv(65536)
            if not data:
                break
            buf += data
            while True:
                idx = buf.find(b"\n")
                if idx == -1:
                    break
                line, buf = buf[:idx + 1], buf[idx + 1:]
                usock.sendall(rewrite_line(line))
    except OSError:
        pass
    finally:
        try:
            if buf:
                usock.sendall(buf)
        except OSError:
            pass
        _shutdown(usock)


def upstream_to_client(usock, csock):
    """Relay upstream->client raw, no parsing."""
    try:
        while True:
            data = usock.recv(65536)
            if not data:
                break
            csock.sendall(data)
    except OSError:
        pass
    finally:
        _shutdown(csock)


def _shutdown(sock):
    try:
        sock.shutdown(socket.SHUT_WR)
    except OSError:
        pass


def handle(csock, addr):
    try:
        usock = socket.create_connection((UPSTREAM_HOST, UPSTREAM_PORT), timeout=30)
    except OSError as e:
        log("upstream connect failed:", e)
        csock.close()
        return
    usock.settimeout(None)
    csock.settimeout(None)
    t1 = threading.Thread(target=client_to_upstream, args=(csock, usock), daemon=True)
    t2 = threading.Thread(target=upstream_to_client, args=(usock, csock), daemon=True)
    t1.start(); t2.start()
    t1.join(); t2.join()
    for s in (csock, usock):
        try: s.close()
        except OSError: pass


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LISTEN_HOST, LISTEN_PORT))
    srv.listen(50)
    log(f"IMAP charset-strip proxy: listening on {LISTEN_HOST}:{LISTEN_PORT} "
        f"-> {UPSTREAM_HOST}:{UPSTREAM_PORT}")
    while True:
        csock, addr = srv.accept()
        threading.Thread(target=handle, args=(csock, addr), daemon=True).start()


if __name__ == "__main__":
    main()
