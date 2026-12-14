# TETRA 실차 주행 · 하향 45° RealSense + MPPI

45° 브라켓을 장착하고 저장한 지도와 같은 장소에서 실행한다. 기존 Nav2, SLAM, 정지 시험 런치는 종료한다. 이 워크스페이스는 빌드한 상태다. 코드를 다른 PC로 옮겼다면 ROS 2 Humble과 `ros-humble-nav2-mppi-controller`를 설치하고 먼저 워크스페이스를 빌드한다.

## USB 연결

테트라와 라이다를 연결한 후 `ls -l /dev/tetra/motor /dev/tetra/lidar`로 확인한다. 장치 규칙이 없다면 브링업을 실행하기 전에만 다음 명령을 사용한다.

```bash
sudo bash ~/tetra_ws/src/TETRA_ROS2_M/scripts/setup_usb.sh
```

## 터미널 1 · 테트라, 라이다, RealSense

```bash
source ~/tetra_ws/install/setup.bash
ros2 launch tetra_bringup tetra_bringup.launch.py enable_realsense:=true use_rviz:=false
```

## 터미널 2 · MPPI 내비게이션

```bash
source ~/tetra_ws/install/setup.bash
ros2 launch tetra_navigation2 tetra_navigation.launch.py \
  profile:=mppi_45 \
  map:="$HOME/tetra_ws/src/TETRA_ROS2_M/maps/my_map.yaml" \
  use_sim_time:=false
```

`profile:=mppi_45`가 있어야 MPPI가 선택된다. 생략하면 기존 DWB와 로컬·글로벌 뎁스 설정을 사용한다. 카메라 각도는 `tetra.xacro`의 실장 위치로 결정된다.

## 터미널 3 · Nav2 RViz

```bash
source ~/tetra_ws/install/setup.bash
ros2 launch tetra_navigation2 rviz_launch.py
```

## 목표를 지정하기 전

1. 로봇을 정지해 두고 비상정지를 준비한다. RViz의 `2D Pose Estimate`로 현재 위치와 방향을 지정하고 라이다 점과 지도 벽이 겹치는지 확인한다. Nav2가 활성화될 때까지 기다린다.
2. 별도 터미널에서 아래 명령으로 MPPI 및 센서 입력을 확인한다. 첫 결과는 `nav2_mppi_controller::MPPIController`여야 한다. 필터를 통과한 점이 없는 바닥에서도 점군 메시지 자체는 계속 들어와야 한다.

```bash
source ~/tetra_ws/install/setup.bash
ros2 param get /controller_server FollowPath.plugin
ros2 lifecycle get /controller_server
ros2 topic echo /scan --once --field header --qos-reliability best_effort
ros2 topic echo /camera1/depth/obstacle_points --once --field header
```

3. 정면 약 1 m에 낮은 상자를 놓는다. RViz에서 `/camera1/depth/obstacle_points`를 PointCloud2로, `/local_costmap/costmap`을 Map으로 표시한다. 상자가 올바른 위치에 등록되고 치우면 사라지는지 확인한다. 라이다에 잡히지 않는 상자는 글로벌 지도에 표시되지 않는다.
4. 첫 주행은 주변과 후방을 비운 상태에서 짧은 목표로 시작한다. 위치·장애물 표시가 틀리거나 드라이버가 종료되면 목표를 보내지 않는다. 사람을 장애물로 사용하지 않는다. 다른 속도 명령이나 조이스틱을 동시에 쓰지 않는다.

**센서가 끊기면 목표부터 취소한다.** MPPI 프로필에서는 스캔 또는 필터링한 점군이 0.5초 이상 오래되면 Nav2 출력을 0으로 제한한다. 센서가 복구되면 남아 있는 목표를 향해 다시 움직일 수 있다. 경로 추종 실패 시 기존 복구 동작으로 코스트맵 초기화와 후진도 가능하다. 소프트웨어 감시만으로 충돌 방지를 보장할 수 없다.
