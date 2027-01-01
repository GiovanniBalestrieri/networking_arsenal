# Shared helpers, sourced by the scripts.
if [[ -t 1 ]]; then R=$'\e[31m' G=$'\e[32m' Y=$'\e[33m' B=$'\e[1m' N=$'\e[0m'; else R='' G='' Y='' B='' N=''; fi
ok()   { echo "${G}[ OK ]${N} $*"; }
bad()  { echo "${R}[FAIL]${N} $*"; }
warn() { echo "${Y}[WARN]${N} $*"; }
info() { echo "[INFO] $*"; }
die()  { bad "$*" >&2; exit 64; }
need() { command -v "$1" >/dev/null || die "Missing '$1'. Run ./install-tools.sh"; }

# First physical, non-wireless network card.
wired_iface() {
  local p
  for p in /sys/class/net/*; do
    [[ -e $p/device && ! -d $p/wireless && $(cat "$p/type") == 1 ]] && { basename "$p"; return; }
  done
  return 1
}

pick_iface() {
  IFACE=${1:-$(wired_iface)} || die "No wired card found. Pass its name (see: ip -br link)"
  [[ -e /sys/class/net/$IFACE ]] || die "No such interface: $IFACE"
}
has_link() { [[ $(cat "/sys/class/net/$IFACE/carrier" 2>/dev/null) == 1 ]]; }
