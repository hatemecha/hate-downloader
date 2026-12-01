#!/usr/bin/env bash
# Build a Fedora/RHEL-style RPM from the current tree into dist/.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

NAME="hate-downloader"
VERSION="$(python3 -c 'from app import __version__; print(__version__)')"
RELEASE_TAG="${NAME}-${VERSION}"
TOPDIR="${ROOT}/dist/rpmbuild"
OUTDIR="${ROOT}/dist"

need=(rpm-build rpmdevtools python3-devel python3-pip python3-setuptools python3-wheel pyproject-rpm-macros)
missing=()
for pkg in "${need[@]}"; do
  rpm -q "$pkg" >/dev/null 2>&1 || missing+=("$pkg")
done
if ((${#missing[@]})); then
  echo "Installing build packages: ${missing[*]}"
  if command -v pkexec >/dev/null 2>&1; then
    pkexec dnf install -y "${missing[@]}"
  else
    sudo dnf install -y "${missing[@]}"
  fi
fi

rm -rf "$TOPDIR"
mkdir -p "$TOPDIR"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS} "$OUTDIR"

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "${STAGE}/${RELEASE_TAG}"
# Keep the tarball lean: app + packaging metadata only.
cp -a app packaging pyproject.toml README.md LICENSE CHANGELOG.md THIRD_PARTY.md \
  requirements.txt \
  "${STAGE}/${RELEASE_TAG}/"
tar --exclude=__pycache__ -C "$STAGE" -czf "${TOPDIR}/SOURCES/${RELEASE_TAG}.tar.gz" "$RELEASE_TAG"

# Keep Version: in the shipped .spec aligned with app.__version__.
sed "s/^Version:.*/Version:        ${VERSION}/" \
  packaging/hate-downloader.spec >"${TOPDIR}/SPECS/hate-downloader.spec"

rpmbuild -bb --define "_topdir ${TOPDIR}" "${TOPDIR}/SPECS/hate-downloader.spec"

shopt -s nullglob
built=("${TOPDIR}/RPMS"/*/"${NAME}-${VERSION}"-*.rpm)
if ((${#built[@]} == 0)); then
  echo "RPM build produced no package" >&2
  exit 1
fi
cp -f "${built[@]}" "$OUTDIR/"
mapfile -t installed < <(ls -1 "$OUTDIR"/${NAME}-${VERSION}-*.rpm)
echo "Built:"
printf '  %s\n' "${installed[@]}"
echo
echo "Install with (absolute path; pkexec if sudo has no TTY):"
echo "  sudo dnf install $(realpath "${installed[0]}")"
