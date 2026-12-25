#!/bin/sh
set -e

# If setup exits early or is interrupted, show how to resume it.
on_exit() {
  status=$?

  if [ "$status" -ne 0 ]; then
    echo ""
    echo "Setup did not complete (exit code: $status)."
    echo "To rerun the setup, execute this command from the repository root:"
    echo "  .devcontainer/postCreate.sh"
  fi
}

trap on_exit 0
trap 'exit 130' INT
trap 'exit 143' TERM

git config --global --add safe.directory /hdbeeprice

if ! git rev-parse --show-toplevel >/dev/null 2>&1; then
  echo "ERROR: This script must be run inside a Git repository."
  exit 1
fi

echo "Ello, I've pre-configure helpful quickstart setup script that will setup the following"
echo "- Github CLI sign-in (with access to set your signing keys)"
echo "- Git user.name & user.email"
echo "- SSH git commit signing keys and help to upload it to your github accounts"

echo "if you don't feel like having it automated, feel free to setup these up mannually"
echo ""
echo "=== 1. GitHub CLI Authentication ==="

if ! gh auth status --hostname github.com >/dev/null 2>&1; then
  gh auth login --hostname github.com --git-protocol https --web -s admin:ssh_signing_key
else
  echo "Already authenticated with GitHub CLI."
fi

# Configure Git to use GitHub CLI for HTTPS authentication.
gh config set git_protocol https --host github.com 
gh auth setup-git --hostname github.com

echo ""
echo "=== 2. Git User Identity Setup ==="
CURRENT_NAME=$(git config user.name || true)
CURRENT_EMAIL=$(git config user.email || true)

if [ -z "$CURRENT_NAME" ]; then
  printf "Enter your Git user.name: "
  read -r GIT_NAME
  git config --local user.name "$GIT_NAME"
else
  GIT_NAME="$CURRENT_NAME"
  echo "Git user.name configured as: $GIT_NAME"
fi

if [ -z "$CURRENT_EMAIL" ]; then
  printf "Enter your Git user.email: "
  read -r GIT_EMAIL
  git config --local user.email "$GIT_EMAIL"
else
  GIT_EMAIL="$CURRENT_EMAIL"
  echo "Git user.email configured as: $GIT_EMAIL"
fi

echo "Git identity:"
echo "  Name:  $GIT_NAME"
echo "  Email: $GIT_EMAIL"
echo ""
echo "=== 3. SSH Commit Signing Setup ==="

SSH_DIR="$HOME/.ssh"
mkdir -p "$SSH_DIR"
chmod 700 "$SSH_DIR"

# Generate a unique 6-character hexadecimal nonce.
NONCE=$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n')

SSH_KEY_TITLE="Estatimator Webapp Devcon $NONCE"
SSH_KEY_PATH="$SSH_DIR/id_ed25519_estatimator_devcon_$NONCE"

echo "Generating SSH signing key: $SSH_KEY_TITLE"

ssh-keygen -t ed25519 -C "$SSH_KEY_TITLE" -f "$SSH_KEY_PATH" -N ""

# Upload the public key to GitHub specifically as a signing key.
gh ssh-key add "$SSH_KEY_PATH.pub" --type signing --title "$SSH_KEY_TITLE"

# Configure Git to use SSH for commit signing.
git config --local gpg.format ssh
git config --local user.signingkey "$SSH_KEY_PATH.pub"
git config --local commit.gpgsign true

echo "SSH commit signing successfully configured!"
echo "Key title: $SSH_KEY_TITLE"
echo "Public key: $SSH_KEY_PATH.pub"

echo ""
echo "Regarding the signing keys, they are optional keys use the sign the git commits"
echo "These doesn't grant any access to your github accounts"
echo "Feel free to delete '$SSH_KEY_TITLE' from your Github account after we get our grades"

echo ""
echo "=== 4. Git Remote Origin Setup ==="
EXPECTED_ORIGIN="https://github.com/acidMyke/hdbeeprice.git"

if git remote get-url origin >/dev/null 2>&1; then
  git remote set-url origin "$EXPECTED_ORIGIN"
  git remote set-url origin "$EXPECTED_ORIGIN" --push
  echo "Updated Git remote origin to: $EXPECTED_ORIGIN"
else
  git remote add origin "$EXPECTED_ORIGIN"
  echo "Added Git remote origin: $EXPECTED_ORIGIN"
fi


echo ""
echo "=== 7. Environment Variable ==="


ENV_FILE="backend/.env"
EXAMPLE_FILE="backend/.env.example"

for KEY in JWT_SECRET_KEY OTP_HMAC_SECRET_KEY; do
    if ! grep -q "^$KEY=." "$ENV_FILE"; then
        SECRET=$(openssl rand -hex 32)

        if grep -q "^$KEY=" "$ENV_FILE"; then
            sed -i.bak "s|^$KEY=.*|$KEY=$SECRET|" "$ENV_FILE"
            rm -f "$ENV_FILE.bak"
        else
            # Start a new line if the file does not end with one.
            [ -z "$(tail -c 1 "$ENV_FILE" 2>/dev/null)" ] || echo >> "$ENV_FILE"
            echo "$KEY=$SECRET" >> "$ENV_FILE"
        fi

        echo "$KEY generated."
    else
        echo "$KEY already configured. Skipping."
    fi
done

if ! grep -q "# --- DEVCONTAINER CUSTOM ---" ~/.zshrc; then
  cat << 'EOF' >> ~/.zshrc

# --- DEVCONTAINER CUSTOM ---
_find_repo_root() {
  local dir="$PWD"
  while [[ "$dir" != "/" ]]; do
    if [[ "$(basename "$dir")" == "hdbeeprice" ]]; then
      echo "$dir"
      return 0
    fi
    dir="$(dirname "$dir")"
  done
  return 1
}

pnpm() {
  local repo_root
  if repo_root="$(_find_repo_root)"; then
    if [[ "$PWD" != "$repo_root/web_app"* ]]; then
      cd "$repo_root/web_app" || return 1
    fi
  fi
  command pnpm "$@"
}

uv() {
  local repo_root
  if repo_root="$(_find_repo_root)"; then
    if [[ "$PWD" != "$repo_root/backend"* ]]; then
      cd "$repo_root/backend" || return 1
    fi
  fi
  command uv "$@"
}

EOF
fi