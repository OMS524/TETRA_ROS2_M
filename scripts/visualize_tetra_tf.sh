#!/usr/bin/env bash
# Open the working tree's TETRA model and TF frames in RViz.
set -eo pipefail

repo_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
workspace_dir="$(cd -- "$repo_dir/../.." && pwd)"
if [[ ! -r "$workspace_dir/install/local_setup.bash" ]]; then
  echo "워크스페이스에서 먼저 colcon build --packages-select tetra_description --symlink-install 을 실행하세요." >&2
  exit 1
fi

source /opt/ros/humble/setup.bash
source "$workspace_dir/install/local_setup.bash"
description_dir="$repo_dir/tetra_description"
exec ros2 launch "$description_dir/launch/visualize_tetra_tf.launch.xml" \
  "description_dir:=$description_dir"
