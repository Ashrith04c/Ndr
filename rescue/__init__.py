"""Keep private shipment state out of SDK tracing and HTTP diagnostics."""
import logging
import os

# This app handles raw customer messages locally in the graph.
for _flag in ('LANGSMITH_TRACING','LANGCHAIN_TRACING_V2','LANGCHAIN_TRACING'):
    os.environ[_flag]='false'


class _PrivateTransport(logging.Filter):
    def filter(self,record):
        # HTTP client and ASGI access records may include URLs, phone IDs or webhook tokens.
        return False


for _name in ('httpx','httpcore.connection','httpcore.http11','httpcore.http2',
              'httpcore.proxy','httpcore.socks','uvicorn.access'):
    logging.getLogger(_name).addFilter(_PrivateTransport())
