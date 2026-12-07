# RekaKarbon Infrastructure as Code (`infra/`)

Declarative **Ansible + Docker Compose + GHCR + Caddy** infrastructure for provisioning and operating the entire RekaKarbon dMRV & Blockchain prototype on a **single Linux VPS**, while hosting the React frontend on **GitHub Pages**.

---

## Architecture Overview

| Layer                               | Runtime                                                                                                                                                                             | Managed By                                                                             |
| :---------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------- |
| **Frontend** (`apps/frontend/`)     | Static SPA on GitHub Pages (`rekakarbon.farrelad.com`)                                                                                                                              | `.github/workflows/deploy-frontend.yml`                                                |
| **Unified App Stack** (Single VPS)  | GHCR NestJS Backend (`node:24.15.0-bookworm-slim` + ONNX + `uv` ML retrain) + PostgreSQL 18 + MinIO S3 + Single-Node Besu EVM (`--network=dev`, Chain ID `1337`) + Caddy Auto-HTTPS | `infra/ansible/roles/backend_stack` + `infra/compose/docker-compose.prod.yml`          |
| **Smart Contracts** (`blockchain/`) | Ephemeral Hardhat container targeting local Besu RPC (`127.0.0.1:8545`)                                                                                                             | `infra/ansible/roles/blockchain_contracts` + `.github/workflows/deploy-blockchain.yml` |

### Directory Layout

```text
infra/
├── README.md                              # This runbook
├── compose/
│   ├── Caddyfile.j2                       # Automatic Let's Encrypt HTTPS reverse proxy template
│   └── docker-compose.prod.yml            # Unified Postgres + MinIO + Besu + Migrate + Backend + Caddy
└── ansible/
    ├── ansible.cfg
    ├── requirements.yml
    ├── inventories/production/
    │   ├── hosts.yml.example              # Copy to hosts.yml (gitignored)
    │   └── group_vars/all.yml.example     # Copy to all.yml + create vault.yml (gitignored)
    ├── playbooks/
    │   ├── bootstrap.yml                  # Day-0 OS hardening, UFW, Docker Engine
    │   ├── deploy-backend.yml             # Day-2 Unified stack + DB migrations + Caddy deploy
    │   ├── deploy-contracts.yml           # Day-2 Smart contract deploy/verify against Besu
    │   └── site.yml                       # Full end-to-end deploy from zero
    └── roles/
        ├── common/                        # Base packages, deploy user, SSH hardening, UFW
        ├── docker/                        # Official Docker Engine, Compose v2, log rotation
        ├── backend_stack/                 # Renders .env + Caddyfile, pulls GHCR, migrates & starts
        └── blockchain_contracts/          # Ephemeral Hardhat deploy against loopback Besu RPC
```

---

## Redeploy from Zero Runbook

### 1. Prerequisites

- One fresh **Ubuntu 24.04 LTS** VPS with SSH key access (`root` or sudo-enabled user for Day-0 bootstrap).
- DNS `A` record pointing `api.rekakarbon.farrelad.com` to your VPS public IP (required for Caddy's automatic Let's Encrypt TLS certificate).
- Local control machine (Linux / macOS / WSL2) with **uv** and **Ansible** (`ansible-core >= 2.18`) installed:
  ```bash
  uv tool install "ansible-core>=2.18,<2.20"
  ansible-galaxy collection install -r infra/ansible/requirements.yml
  ```

### 2. Configure Inventory & Vault Secrets

```bash
cp infra/ansible/inventories/production/hosts.yml.example \
   infra/ansible/inventories/production/hosts.yml

cp infra/ansible/inventories/production/group_vars/all.yml.example \
   infra/ansible/inventories/production/group_vars/all.yml
```

Edit `hosts.yml` with your VPS IP address, then create your encrypted secrets file:

```bash
ansible-vault create infra/ansible/inventories/production/group_vars/vault.yml
```

Example contents for `vault.yml`:

```yaml
db_password: 'replace-with-strong-postgres-password'
jwt_secret: 'replace-with-64-char-random-jwt-secret'
minio_root_password: 'replace-with-strong-minio-password'
blockchain_private_key: '0x...'
# Optional (if GHCR package is private):
# ghcr_username: "<github-username>"
# ghcr_token: "ghp_..."
```

### 3. Provision & Deploy from Zero

```bash
cd infra/ansible

# 1. Day-0 bootstrap (run as initial root/ubuntu user if rekakarbon user doesn't exist yet)
ansible-playbook -i inventories/production/hosts.yml playbooks/bootstrap.yml \
  -u root --ask-vault-pass

# 2. Full deployment (Postgres + MinIO + Besu + Backend + Caddy + Smart Contracts)
ansible-playbook -i inventories/production/hosts.yml playbooks/site.yml \
  --ask-vault-pass \
  -e "blockchain_deployment_mode=deploy-new" \
  -e "blockchain_allow_deploy_new=true" \
  -e "run_seed=true"
```

After the first `deploy-new` run, copy the deployed `RekaKarbon` and `EmissionReportRegistry` addresses from `/opt/rekakarbon/contracts/shared/deployment-info.json` into `all.yml` (and your GitHub `BACKEND_ENV` secret), then re-run `deploy-backend.yml`.

### 4. Verify Health

```bash
# Backend API over automatic HTTPS
curl -fsS https://api.rekakarbon.farrelad.com/health

# Local Besu JSON-RPC (on the VPS)
curl -fsS -X POST http://127.0.0.1:8545 \
  -H 'Content-Type: application/json' \
  --data '{"jsonrpc":"2.0","method":"eth_chainId","params":[],"id":1}'
```

---

## GitHub Actions CI/CD Secrets & Variables

Once Day-0 `bootstrap.yml` has provisioned your VPS, ongoing deployments run via GitHub Actions (`workflow_dispatch`) using a single set of VPS credentials:

### Required Secrets

| Secret                    | Used By                                       | Description                                                                                               |
| :------------------------ | :-------------------------------------------- | :-------------------------------------------------------------------------------------------------------- |
| `BACKEND_SSH_HOST`        | `deploy-backend.yml`, `deploy-blockchain.yml` | VPS hostname or IP                                                                                        |
| `BACKEND_SSH_USERNAME`    | `deploy-backend.yml`, `deploy-blockchain.yml` | Non-root SSH user (e.g. `rekakarbon`)                                                                     |
| `BACKEND_SSH_PRIVATE_KEY` | `deploy-backend.yml`, `deploy-blockchain.yml` | Ed25519 SSH private key (replaces legacy password auth)                                                   |
| `BACKEND_ENV`             | `deploy-backend.yml`                          | Full `.env` block (`DB_PASSWORD`, `JWT_SECRET`, `MINIO_ROOT_PASSWORD`, `PRIVATE_KEY`, contract addresses) |
| `BLOCKCHAIN_PRIVATE_KEY`  | `deploy-blockchain.yml`                       | EVM deployer private key                                                                                  |

### Optional Repository Variables

| Variable              | Default                       | Description                               |
| :-------------------- | :---------------------------- | :---------------------------------------- |
| `API_DOMAIN`          | `api.rekakarbon.farrelad.com` | Domain served by Caddy with automatic TLS |
| `BACKEND_PROJECT_DIR` | `/opt/rekakarbon`             | Base directory on VPS                     |
| `BACKEND_SSH_PORT`    | `22`                          | SSH port on VPS                           |
| `BESU_CHAIN_ID`       | `1337`                        | Chain ID for single-node Besu dev network |

---

## Rollback Procedure

Every backend release is pushed to GHCR with an immutable `sha-<commit>` tag:

1. Open **Actions -> Deploy NestJS Backend (GHCR + Ansible) -> Run workflow**.
2. Set `image_tag` to the previous known-good tag (e.g. `sha-bec08a3`).
3. Ansible pulls that tag and restarts the `backend` container cleanly.
