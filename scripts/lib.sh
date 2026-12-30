# shellcheck shell=bash
# Shared by check.sh and verify.sh: runs named steps side by side and prints one
# line per step. The full output of a step is shown only when it fails.

LOGS="$(mktemp -d "${TMPDIR:-/tmp}/rally-check.XXXXXX")"
STEP_NAMES=()
STEP_PIDS=()

step() { # step <name> <directory> <command...>: start it in the background
  local name="$1" dir="$2" start=$SECONDS
  shift 2
  (
    cd "$dir" || exit 1
    if "$@" >"$LOGS/$name.log" 2>&1; then
      echo "ok    $name ($((SECONDS - start))s)"
    else
      echo "FAIL  $name ($((SECONDS - start))s)"
      exit 1
    fi
  ) &
  STEP_NAMES+=("$name")
  STEP_PIDS+=("$!")
}

finish_steps() { # wait for every step, then show why any of them failed
  local failed=() i name
  for i in "${!STEP_PIDS[@]}"; do
    wait "${STEP_PIDS[$i]}" || failed+=("${STEP_NAMES[$i]}")
  done
  STEP_NAMES=()
  STEP_PIDS=()
  [[ ${#failed[@]} -eq 0 ]] && return 0
  for name in "${failed[@]}"; do
    echo
    echo "===== $name (last 60 lines of $LOGS/$name.log)"
    tail -n 60 "$LOGS/$name.log"
  done
  return 1
}
