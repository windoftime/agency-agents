FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git openssh-client ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ARG GNOSIS_MCP_VERSION=0.17.5
RUN pip install --no-cache-dir "gnosis-mcp[embeddings,web]==${GNOSIS_MCP_VERSION}"

ENV XDG_DATA_HOME=/models \
    GNOSIS_MCP_EMBED_PROVIDER=local \
    GNOSIS_MCP_EMBED_MODEL=Xenova/bge-small-zh-v1.5 \
    GNOSIS_MCP_EMBED_DIM=512 \
    GNOSIS_MCP_COLLAPSE_BY_DOC=true \
    GNOSIS_MCP_DATABASE_URL=/data/kb.db \
    GNOSIS_MCP_HOST=0.0.0.0 \
    GNOSIS_MCP_PORT=8000 \
    KB_DATA=/data \
    KB_REPOS_CONF=/config/repos.conf

# The server usually has no internet access, so the embedding model is baked in.
# If the build host cannot reach huggingface.co either, put the files under
# models/gnosis-mcp/models/Xenova--bge-small-zh-v1.5/ first (see README).
COPY models/ /models/
RUN python -c "from gnosis_mcp.local_embed import get_embedder; \
get_embedder('Xenova/bge-small-zh-v1.5', 512).embed(['预热'])"

COPY scripts/ /app/scripts/
RUN chmod +x /app/scripts/*.sh /app/scripts/*.py

VOLUME ["/data"]
EXPOSE 8000
CMD ["python", "/app/scripts/kb_serve.py", "serve", "--transport", "streamable-http", "--rest"]
