# Deploy the full application

This is a Python service with a Node Omega worker, fitted models and SQLite. GitHub hosts source and release assets. It does not run this service. For the live judging slot, the [Windows launcher](QUICKSTART.md) supports the complete local workflow and optional Qwen.

## Docker host

The following commands target a private Linux host with Git, Python 3.13, Docker Engine, the Compose plugin and curl. Use a trusted copy because the model artifacts are executable. Initial setup needs internet access. The restore step retrieves the omitted research inputs before Docker copies its allowlist. This deployment uses the existing loopback port and a persistent named volume.

```sh
git clone --branch v3.0.0 --depth 1 https://github.com/lucky07-07/SpecProof.git
cd SpecProof
python3.13 -m submission.verify
python3.13 -m submission.acceptance
python3.13 -m submission.restore
umask 077
mkdir -p "$HOME/.config/specproof"
KEYFILE="$HOME/.config/specproof/compose.env"
if [ ! -e "$KEYFILE" ]; then
  python3.13 -c 'import secrets; print("SPECPROOF_API_KEY="+secrets.token_urlsafe(36))' > "$KEYFILE"
fi
docker compose --env-file "$KEYFILE" -f trust/compose.yaml up --build -d --wait --wait-timeout 180
docker compose --env-file "$KEYFILE" -f trust/compose.yaml ps
curl --fail http://127.0.0.1:8812/readyz
```

Access the key privately from the protected file and use the dashboard login. Never paste it into chat, URLs or captures. A remote operator can forward the loopback port from a workstation with OpenSSH. Replace the SSH target with the actual authorized account and host.

```sh
ssh -N -L 8812:127.0.0.1:8812 operator@your-host
```

Open [the guided workspace](http://127.0.0.1:8812/#guide) on the workstation. Use a warm-up batch before timed runs. Stop the service without deleting data using the following command from the project root.

```sh
docker compose --env-file "$HOME/.config/specproof/compose.env" -f trust/compose.yaml down
```

## Verify before exposing a service

```sh
docker build -f trust/Dockerfile -t specproof:check .
docker run --rm --init --network none -i specproof:check python - < trust/tests/container.py
```

The test starts an isolated server with an ephemeral key. It checks unauthenticated rejection, historical data, recorded demo evidence, real worker replacement, zero duplicate staging, a blocked feed and a three-entry journal.

For an externally accessible deployment, provision a specific approved host, persistent encrypted storage, TLS, rate limiting and authenticated private ingress. Set `SPECPROOF_ORIGIN` to the exact HTTPS origin, preserve Host at the proxy, and keep port 8812 private. Configure optional `FI_API_KEY` and `FI_SECRET_KEY` in the deployment secret manager only if remote processing is approved. Use one supervisor per database. The default image supports local consensus and optional Future AGI, with no Ollama weights. See [security and limits](trust/docs/DEPLOYMENT.md). Do not expose desktop mode or use a shared public login.
