#!/bin/bash
set -euo pipefail

bucket=$1
sha=$2
version=$3
region=$4
target=$5
[[ $(cat /etc/tictactest/environment) == "$target" ]]
[[ $sha =~ ^[0-9a-f]{64}$ && $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]

exec 9>/run/lock/tictactest-deploy.lock
flock -w 20 9
root=/opt/tictactest
destination="$root/releases/$sha"
stage=$(mktemp -d "$root/releases/.incoming.XXXXXX")
link="$root/.current-$$"
trap 'rm -rf "$stage"; rm -f "$link"' EXIT
if [[ ! -d "$destination" ]]; then
  aws s3 cp "s3://$bucket/artifacts/$sha.jar" "$stage/game.jar" --region "$region" --only-show-errors
  printf '%s  %s\n' "$sha" "$stage/game.jar" | sha256sum -c -
  printf '{"version":"%s","sha256":"%s"}\n' "$version" "$sha" > "$stage/version.json"
  chmod 0755 "$stage"
  chmod 0644 "$stage/game.jar" "$stage/version.json"
  mv -T "$stage" "$destination"
fi
printf '%s  %s\n' "$sha" "$destination/game.jar" | sha256sum -c -
expected=$(printf '{"version":"%s","sha256":"%s"}' "$version" "$sha")
[[ $(cat "$destination/version.json") == "$expected" ]]

previous=$(readlink "$root/current" || true)
switch_to() {
  ln -s "$1" "$link"
  mv -Tf "$link" "$root/current"
}
switch_to "$destination"
if ! systemctl restart tictactest || ! systemctl is-active --quiet tictactest; then
  if [[ -n $previous ]]; then
    switch_to "$previous"
    systemctl restart tictactest || true
  else
    rm -f "$root/current"
  fi
  exit 1
fi
