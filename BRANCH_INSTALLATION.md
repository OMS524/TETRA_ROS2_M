# TETRA DS4-M 설치 가이드

**Ubuntu 22.04 · ROS 2 Humble · RPLIDAR A2M12 · RealSense D435 하향 45° · Nav2 MPPI**

설치할 코드는 [OMS524/TETRA_ROS2_M의 `feature/mppi-depth` 브랜치](https://github.com/OMS524/TETRA_ROS2_M/tree/feature/mppi-depth)에 있습니다.
**1~4단계는 로봇 없이 진행**할 수 있습니다. 테스트가 통과하면 5단계부터 장비를 연결하세요.
이미 설치한 PC에서는 [실차 실행 가이드](RUN.md)로 바로 이동하세요.

## 1. Ubuntu와 ROS 2 Humble 준비

Ubuntu 22.04의 새 Bash 터미널에서 시작하세요. 다른 ROS 배포판, 기존 로봇 워크스페이스, Conda 환경이 활성화돼 있으면 먼저 해제하세요.

```bash
grep PRETTY_NAME /etc/os-release
locale charmap
ls /opt/ros/humble/setup.bash
```

Ubuntu 22.04와 `UTF-8`이 표시되고 Humble이 설치돼 있으면 2단계로 넘어갑니다.
`UTF-8`이 표시되지 않으면 이 터미널에서 `export LANG=C.UTF-8 LC_ALL=C.UTF-8`을 실행하세요.

<details>
<summary>ROS 2가 없는 새 Ubuntu 22.04 PC에서 Humble Desktop 설치하기</summary>

[ROS 2 Humble 공식 설치 안내](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html)에 따른 명령입니다.
아래 과정은 시스템 패키지도 업데이트합니다. 변경 목록을 확인하고, 재부팅이 필요하면 재부팅 후 이어서 진행하세요.

```bash
sudo apt update
sudo apt upgrade
sudo apt install -y software-properties-common curl ca-certificates
sudo add-apt-repository -y universe
```

ROS 2 패키지 저장소를 등록합니다. 다운로드가 실패하면 다음 단계로 넘어가지 마세요.

```bash
release_url=$(curl -fsSL -o /dev/null -w '%{url_effective}' \
  https://github.com/ros-infrastructure/ros-apt-source/releases/latest) &&
version=${release_url##*/} &&
deb_dir=$(mktemp -d) &&
curl -fsSL -o "$deb_dir/ros2-apt-source.deb" \
  "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${version}/ros2-apt-source_${version}.jammy_all.deb" &&
sudo dpkg -i "$deb_dir/ros2-apt-source.deb"
```

```bash
sudo apt update
sudo apt install -y ros-humble-desktop ros-dev-tools
```

</details>

## 2. 개인 저장소에서 브랜치 받기

기본 경로는 `~/tetra_ws/src/TETRA_ROS2_M`입니다. 이미 같은 폴더가 있다면 아래 복제 명령을 건너뛰고 기존 저장소의 주소와 브랜치를 먼저 확인하세요. 다른 ROS 배포판에서 만든 `build`, `install` 폴더는 재사용하지 마세요.

```bash
sudo apt update
sudo apt install -y git
mkdir -p ~/tetra_ws/src
cd ~/tetra_ws/src
git clone --branch feature/mppi-depth --recurse-submodules \
  https://github.com/OMS524/TETRA_ROS2_M.git
```

```bash
cd ~/tetra_ws/src/TETRA_ROS2_M
git remote get-url origin
git branch --show-current
git submodule status
```

`origin`은 `OMS524/TETRA_ROS2_M`, 브랜치는 `feature/mppi-depth`여야 합니다.
마지막 줄에 라이다 드라이버 `sllidar_ros2`가 표시됩니다. 커밋 번호 앞에 `-`가 있으면 같은 폴더에서 `git submodule update --init --recursive`를 실행하세요.

<details>
<summary>이미 개인 저장소의 main 브랜치를 받은 경우</summary>

위에서 `origin`이 개인 저장소임을 확인한 뒤 `git status --short`로 변경 사항을 확인하세요.
변경 사항이 있으면 먼저 작업을 저장하세요. 아래 명령은 현재 폴더의 브랜치를 전환합니다.

```bash
cd ~/tetra_ws/src/TETRA_ROS2_M
git fetch origin &&
git switch feature/mppi-depth &&
git pull --ff-only origin feature/mppi-depth &&
git submodule update --init --recursive
```

</details>

## 3. 의존성 설치와 빌드

설치 스크립트는 일반 사용자로 실행하세요. 필요한 순간에만 관리자 암호를 요청합니다.
`psmisc`는 USB 설정에, `ros-humble-sensor-msgs-py`는 4단계 모의 테스트에 사용합니다.

```bash
source /opt/ros/humble/setup.bash
echo "$ROS_DISTRO"
cd ~/tetra_ws/src/TETRA_ROS2_M
sudo apt install -y build-essential cmake psmisc usbutils ros-humble-sensor-msgs-py
bash scripts/install_humble_dependencies.sh
```

`ROS_DISTRO`는 `humble`이어야 합니다. 스크립트가 `colcon`과 `rosdep`을 준비하고 Nav2, MPPI, PCL, RealSense SDK 등 패키지 의존성을 설치합니다.
RealSense ROS 드라이버는 이 저장소에 포함되어 있습니다. 새 PC에서는 [ROS 패키지로 제공되는 SDK](https://github.com/realsenseai/realsense-ros/blob/ros2-master/README.md#installation-on-ubuntu)를 사용합니다.
이때 MPPI 패키지는 `ros-humble-nav2-mppi-controller`, SDK는 `ros-humble-librealsense2`입니다.

빌드는 **워크스페이스 최상위 폴더**에서 진행합니다. 저장된 지도로 주행하는 팀원은 아래 명령으로 브링업과 Nav2에 필요한 패키지만 빌드하면 됩니다.

```bash
cd ~/tetra_ws
source /opt/ros/humble/setup.bash
MAKEFLAGS="-j2" colcon build --base-paths src/TETRA_ROS2_M \
  --packages-up-to tetra_bringup tetra_navigation2 \
  --symlink-install --parallel-workers 2 --cmake-args -DBUILD_TESTING=OFF
```

현재 브랜치 기준으로 마지막에 `17 packages finished`가 표시됩니다. `failed`나 `aborted`가 있으면 먼저 해당 오류를 해결하세요.
Cartographer로 새 지도를 만들거나 저장소 전체를 빌드하려면 위 명령에서 `--packages-up-to tetra_bringup tetra_navigation2` 줄 전체를 빼고 실행하세요.

## 4. 장비 연결 전 설치 확인

```bash
source ~/tetra_ws/install/setup.bash
ros2 pkg prefix tetra_navigation2
ros2 pkg prefix nav2_mppi_controller
ros2 pkg prefix sllidar_ros2
ros2 pkg prefix realsense2_camera
ldd "$(ros2 pkg prefix realsense2_camera)/lib/librealsense2_camera.so" | grep -E 'librealsense2\.so|not found'
```

`tetra_navigation2`, `sllidar_ros2`, `realsense2_camera`는 `~/tetra_ws/install` 아래 경로가 나와야 합니다.
마지막 줄에 `librealsense2.so`의 실제 경로가 표시되고 `not found`가 없어야 합니다.

다음 두 테스트는 가상 모터와 모의 센서 데이터를 사용합니다. 실제 브링업과 Nav2를 종료한 상태에서 실행하세요.

```bash
source ~/tetra_ws/install/setup.bash
cd ~/tetra_ws/src/TETRA_ROS2_M
python3 tests/humble_bringup_smoke.py && \
python3 tests/humble_nav_smoke.py --profile mppi_45
```

두 테스트 모두 `PASS`가 출력되고 오류 없이 끝나면 소프트웨어 설치 확인이 끝납니다.
실제 카메라 인식, 장착 각도, 모터 통신과 제동은 별도로 확인해야 합니다.

## 5. 실물 USB 설정

테트라 전원을 켜고 모터 USB, 라이다 한 대, D435를 연결하세요. 브링업과 시리얼 포트를 사용하는 프로그램은 종료합니다.
새 PC에서 처음 연결하거나 라이다를 교체했을 때 다음 명령을 실행합니다.

```bash
cd ~/tetra_ws/src/TETRA_ROS2_M
sudo bash scripts/setup_usb.sh
```

스크립트는 모터와 라이다의 장치 이름을 고정하고 사용자를 `dialout` 그룹에 추가합니다.
처음 추가됐다면 **Ubuntu에서 로그아웃 후 다시 로그인**하고 아래 명령으로 확인하세요.

```bash
source ~/tetra_ws/install/setup.bash
id -nG
ls -l /dev/tetra/motor /dev/tetra/lidar
lsusb
rs-enumerate-devices -s
```

`dialout`과 두 장치 경로가 있어야 합니다. 마지막 명령에 D435가 표시되는지 확인하세요. 카메라는 `/dev/tetra/`에 등록되지 않습니다.

<details>
<summary>lsusb에는 D435가 보이는데 SDK에서 USB 접근 권한 오류가 나는 경우</summary>

`setup_usb.sh`는 카메라 권한을 설정하지 않습니다. 아래는 Ubuntu 데스크톱에 직접 로그인한 사용자가 [D435의 USB ID 8086:0b07](https://github.com/realsenseai/librealsense/blob/v2.59.2/src/ds/d400/d400-private.h) 장치에 접근하도록 하는 규칙입니다.
해당 ID를 확인하고, 기존 RealSense 권한 규칙이 없는 PC에서만 적용하세요.

```bash
lsusb -d 8086:0b07
find /etc/udev/rules.d /lib/udev/rules.d -iname '*realsense*.rules'
```

첫 명령에 D435가 표시되고 두 번째 명령의 출력이 비어 있는 경우에만 다음 블록을 실행합니다.

```bash
printf '%s\n' 'SUBSYSTEM=="usb", ATTR{idVendor}=="8086", ATTR{idProduct}=="0b07", TAG+="uaccess"' | \
  sudo tee /etc/udev/rules.d/70-tetra-realsense-d435.rules
sudo udevadm control --reload-rules
```

카메라 USB를 뺐다가 다시 연결하고 일반 사용자로 `rs-enumerate-devices -s`를 재실행하세요.

</details>

## 6. 실차 실행

**브링업 시 모터 서보가 켜집니다.** 주변과 후방을 비우고 비상정지를 준비하세요.
예시 지도는 저장소의 `maps/my_map.yaml`과 `my_map.pgm`입니다. 지도를 만든 장소와 다르면 해당 공간의 지도 YAML 절대 경로로 `map`을 변경하세요.

**터미널 1 · 테트라, 라이다, D435**

```bash
source ~/tetra_ws/install/setup.bash
ros2 launch tetra_bringup tetra_bringup.launch.py enable_realsense:=true use_rviz:=false
```

**터미널 2 · 45° MPPI 내비게이션**

```bash
source ~/tetra_ws/install/setup.bash
ros2 launch tetra_navigation2 tetra_navigation.launch.py \
  profile:=mppi_45 \
  map:="$HOME/tetra_ws/src/TETRA_ROS2_M/maps/my_map.yaml" \
  use_sim_time:=false
```

`profile:=mppi_45`를 생략하면 기본 DWB가 실행됩니다. MPPI 프로필은 뎁스 장애물을 로컬 코스트맵에 반영합니다. 뎁스 필터는 Nav2와 함께 실행됩니다.

**터미널 3 · RViz**

```bash
source ~/tetra_ws/install/setup.bash
ros2 launch tetra_navigation2 rviz_launch.py
```

RViz에서 `2D Pose Estimate`로 로봇 위치와 방향을 지정한 뒤 라이다 점이 지도 벽과 겹치는지 확인하세요.
**목표를 보내기 전에 [실차 점검 절차](RUN.md#목표를-지정하기-전)에 따라 MPPI 활성화, 센서 수신, 낮은 장애물의 표시와 제거를 확인하세요.**
주행 중 MPPI 후보 궤적은 RViz의 `MPPI Trajectories`에서 볼 수 있습니다.

## 자주 생기는 문제

| 증상 | 확인할 내용 |
|---|---|
| `Package 'tetra_navigation2' not found` | 새 터미널마다 `source ~/tetra_ws/install/setup.bash`를 실행하세요. |
| `sllidar_ros2`를 찾지 못함 | 저장소에서 `git submodule update --init --recursive` 실행 후 3단계부터 다시 진행하세요. |
| 빌드 중 `cc1plus`가 `Killed`로 종료됨 | 3단계의 `-j2`와 `--parallel-workers 2`를 각각 `-j1`, `--parallel-workers 1`로 줄여 다시 빌드하세요. |
| 모터 또는 라이다 경로가 없음 | 로봇 전원, USB 연결과 `dialout`을 확인하세요. 다른 CP2102 장치를 분리하고 브링업을 종료한 뒤 5단계를 다시 진행하세요. |
| 뎁스 점군이 안 보임 | 브링업 후 `/camera1/depth/color/points`, Nav2 실행 후 `/camera1/depth/obstacle_points` 순서로 수신 여부를 확인하세요. |

### `librealsense2.so.x.xx: cannot open shared object file`

SDK 버전이 바뀌었거나 다른 PC의 빌드 결과를 재사용하면 발생할 수 있습니다.
실행 중인 노드를 모두 종료하고 새 터미널에서 이 PC의 SDK를 기준으로 카메라 패키지를 다시 빌드한 뒤 4단계를 반복하세요.

```bash
source /opt/ros/humble/setup.bash
sudo apt install -y ros-humble-librealsense2
cd ~/tetra_ws
MAKEFLAGS="-j2" colcon build --base-paths src/TETRA_ROS2_M \
  --packages-select realsense2_camera --symlink-install --cmake-clean-cache \
  --cmake-args -DBUILD_TESTING=OFF
```
