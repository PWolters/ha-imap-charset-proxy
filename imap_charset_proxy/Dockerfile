ARG BUILD_FROM
FROM ${BUILD_FROM}

# Install python3 regardless of the base image the Supervisor picks.
# (HA default base is Alpine -> apk; python:slim / debian -> apt-get.)
RUN command -v python3 >/dev/null 2>&1 || { \
      if command -v apk >/dev/null 2>&1; then \
        apk add --no-cache python3; \
      elif command -v apt-get >/dev/null 2>&1; then \
        apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*; \
      else \
        echo "No supported package manager found to install python3" >&2; exit 1; \
      fi; }

COPY imap_charset_proxy.py /imap_charset_proxy.py
CMD [ "python3", "/imap_charset_proxy.py" ]
