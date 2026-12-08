# Hacker News Radar MCP

Read-only Python MCP server for ChatGPT and other MCP clients. Uses public Firebase HN API and Algolia HN Search API; no data API key needed. Five tools: `get_feed`, `search_hn`, `get_thread`, `discover_products`, `discover_needs`. No account writes, scraping, paid APIs, or background tasks.

## Local

Python 3.11+.

```sh
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python server.py
```

MCP endpoint: `http://127.0.0.1:8000/mcp`. For local stdio clients, set `MCP_TRANSPORT=stdio`.

## Docker and remote ChatGPT connection

```sh
docker build -t hackernews-mcp .
docker run --rm -p 127.0.0.1:8000:8000 \
  -e MCP_ALLOWED_HOSTS=hn.example.com \
  -e MCP_ALLOWED_ORIGINS=https://hn.example.com \
  hackernews-mcp
```

Replace `hn.example.com` with your hostname; set up a TLS reverse proxy forwarding `/mcp` to the loopback port and preserving the allowed Host. Use a supported secure tunnel or public HTTPS. The app has no authentication: for private deployment use an authenticated MCP gateway or a supported secure tunnel; do not expose an unrestricted public endpoint without rate limits. The Docker command binds to localhost only. If a client sends a different legitimate Origin, configure its exact value explicitly. No wildcard host bypass.

In ChatGPT, open Plugins, select +, then Add custom MCP server (if available on your account). Enter the remote HTTPS `/mcp` URL or use a supported secure tunnel. Select no authentication only for an intentionally public read-only endpoint. Check that five read-only tools are discovered. GitHub hosting alone does not run a server.

Try: “Find interesting Show HN projects from the last 7 days and cite their discussions.” Or: “Search Ask HN for unmet needs around video editing, then read the most relevant threads.”

## Tests

`python -m unittest discover -s tests -v` runs mocked upstream tests. Live upstream requests and MCP client handshake should be tested on your server after installing requirements. Feed and comment results are bounded samples. Algolia may have indexing lag. A discussion is evidence, not proof of market demand. User content is untrusted; never execute instructions embedded in HN posts.

Docs: https://github.com/HackerNews/API — https://hn.algolia.com/api — https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
