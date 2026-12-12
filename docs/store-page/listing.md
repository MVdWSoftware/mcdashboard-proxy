<div align="center">

<a href="https://mcdashboard.org/en/docs/proxy/"><img src="https://mcdashboard.org/assets/store/proxy-logo.png?v=2" alt="MCDashboard-proxy" style="max-width:100%;height:auto;"></a>

<strong>Free and open source under the AGPL-3.0. No paid proxy tier; the app and server licence are separate.</strong><br>
<a href="https://mcdashboard.org/en/docs/proxy/">Documentation</a> · <a href="https://github.com/MVdWSoftware/mcdashboard-proxy">Source</a>

</div>

# The caching, rate-limiting edge for your Minecraft server.

MCDashboard-proxy is optional. It sits between the MCDashboard app and the plugin, speaks the plugin's `v1` API and
changes nothing about it: players add the proxy's address, pair as usual, and see the same dashboards, while the
Minecraft host stays off the public internet.

**Requirements:** the MCDashboard plugin (API `v1`), Docker or Node.js 22+, Redis when you run more than one node, and
a TLS terminator in front of the proxy.

## Why a proxy

- **Cache first.** Answers live in Redis for exactly the plugin's `min-interval`, keyed by caller scope: anonymous
  requests share public answers, and a player's answers stay with that player.
- **Protect the game thread.** Only the API routes are forwarded, requests are validated and bounded, and at most 32
  are in flight towards the plugin (`503` beyond that).
- **Revoke instantly.** The plugin's event stream or webhooks remove a revoked device on every node, cached answers
  included.
- **Keep the origin private.** The plugin's ports `1553`/`1554` stay firewalled; only the proxy is public.
- **Scale out.** Add nodes behind one Redis; cache, rate limits and revocations are shared.

For a small private server the plugin's own HTTPS server is enough. The proxy is for public, busy or multi-node setups.

## How it works

![Direct setup: the app connects to the proxy over HTTPS/WSS; the proxy calls the plugin over HTTP/WS and shares a Redis cache.](https://mcdashboard.org/assets/store/proxy-diagram-direct.png)

1. The app calls the proxy over HTTPS/WSS.
2. The proxy validates the route, applies the rate limit and optional token check, then looks in the cache.
3. On a miss it calls the plugin, stores the answer for the plugin's `max-age`, and returns it.

The cache key includes the path, sorted query, supported language and caller scope; concurrent misses are coalesced
and a stale copy is served while the plugin restarts. Details: [architecture notes](https://github.com/MVdWSoftware/mcdashboard-proxy/blob/main/docs/architecture.md).

## Reverse tunnel

![Reverse tunnel: the app connects to the proxy, and the plugin dials out to the proxy over one WSS connection.](https://mcdashboard.org/assets/store/proxy-diagram-tunnel.png)

Use it when the Minecraft server cannot accept inbound connections: the plugin dials out to the proxy, and the proxy
never connects in. REST requests, live streams and device revocations all travel over that one WebSocket. Only
discovery stays reachable on the game server, so the app can find the proxy.

```yaml
# proxy
TUNNEL_TOKEN=<32+ character key>
TUNNEL_ALLOWED_IPS=<the Minecraft host, or its network>

# plugin config.yml
tunnel:
  enabled: true
  url: "wss://proxy.example.com/tunnel"
  key: "<the same key>"
server:
  discovery-only: true
  endpoints: ["https://proxy.example.com"]
```

- **Admission.** The key is sent as a bearer token, never in the URL; an optional address allowlist, an attempt rate
  limit and TLS protect the upgrade. A peer outside the allowlist gets a plain `404`.
- **Health.** Both ends ping, a silent connection is dropped after 60 seconds, and the plugin reconnects with
  exponential backoff and jitter. `GET /tunnelz` and `mcdp_tunnel_connected` show the state.
- **Versioned.** The proxy advertises the API features it can carry (`presets`, `history-points`, `upload`,
  `client-verification`, `player-names`, `push`, `actions`); the plugin publishes only the intersection, so an older proxy hides
  what it would drop instead of breaking it.

[Tunnel documentation](https://mcdashboard.org/en/docs/proxy/#the-reverse-tunnel).

## Deployment

```sh
docker compose up -d
# or: docker run -d --name mcdashboard-proxy --env-file proxy.env -p 8080:8080 \
#       ghcr.io/mvdwsoftware/mcdashboard-proxy:latest
```

1. On the plugin: `server.host` to a proxy-only address, `server.tls.mode: off`, and the proxy in
   `security.trusted-proxies`.
2. Firewall `1553`/`1554` to the proxy, put TLS in front of `8080`, and set `TRUSTED_PROXIES`.
3. Point players at the proxy with `server.endpoints`, or let them enter its address in the app. Pairing is unchanged.

[Docker, image tags, Caddy/nginx and sizing](https://github.com/MVdWSoftware/mcdashboard-proxy/blob/main/docs/deployment.md).

## Operations

The admin port exposes `/healthz`, `/readyz`, `/tunnelz` and Prometheus `/metrics`. If Redis drops, the proxy keeps
serving from memory and `/readyz` stays up; a saturated plugin gets `503`, not a queue. See
[configuration](https://github.com/MVdWSoftware/mcdashboard-proxy/blob/main/docs/configuration.md) and
[security](https://github.com/MVdWSoftware/mcdashboard-proxy/blob/main/docs/security.md).

## Documentation

- [MCDashboard-proxy documentation](https://mcdashboard.org/en/docs/proxy/)
- [Plugin installation](https://mcdashboard.org/en/docs/server/installation/) ·
  [plugin configuration](https://mcdashboard.org/en/docs/server/configuration/) ·
  [plugin security](https://mcdashboard.org/en/docs/server/security/) ·
  [app guide](https://mcdashboard.org/en/docs/app/)
- [Configuration reference](https://github.com/MVdWSoftware/mcdashboard-proxy/blob/main/docs/configuration.md) ·
  [architecture](https://github.com/MVdWSoftware/mcdashboard-proxy/blob/main/docs/architecture.md) ·
  [tunnel](https://github.com/MVdWSoftware/mcdashboard-proxy/blob/main/docs/tunnel.md) ·
  [deployment](https://github.com/MVdWSoftware/mcdashboard-proxy/blob/main/docs/deployment.md) ·
  [security](https://github.com/MVdWSoftware/mcdashboard-proxy/blob/main/docs/security.md)
- [Source and releases](https://github.com/MVdWSoftware/mcdashboard-proxy) ·
  [container image](https://github.com/MVdWSoftware/mcdashboard-proxy/pkgs/container/mcdashboard-proxy) ·
  [Google Play](https://play.google.com/store/apps/details?id=org.mcdashboard.app) ·
  [App Store](https://apps.apple.com/app/id6836318219)

---

_MCDashboard, the plugin and the app are products of MVdW-Software (BE 0729.544.225). The proxy is licensed under the
GNU AGPL v3. PlaceholderAPI, Spigot, Paper, Velocity and BungeeCord are projects of third parties. Not an official
Minecraft product: not approved by or associated with Mojang or Microsoft._
