# tetra_navigation2

## 설명
`tetra_navigation2` 패키지는 Tetra 로봇의 내비게이션을 위한 ROS2 설정 및 실행 파일을 제공합니다. 이 패키지는 Behavior Trees, Launch 파일, 매핑 및 파라미터 파일, RViz 설정 등을 포함하여 로봇의 경로 계획, 위치 추정 및 장애물 회피를 지원합니다.

## 의존성
- ament_cmake
- nav2_bringup
- nav2_mppi_controller

## 설치 방법
1. ROS2 워크스페이스를 설정합니다.
2. `tetra_navigation2` 디렉토리를 `src` 폴더에 복사합니다.
3. 워크스페이스 루트에서 다음 명령어를 실행합니다:
   ```bash
   colcon build --packages-select tetra_navigation2
   ```

## 구성 요소
### Behavior Trees
- **`navigate_through_poses_w_replanning_and_recovery.xml`**: 여러 목표 지점을 경유하며 경로를 계획하고 복구 동작을 수행하는 Behavior Tree.
- **`navigate_to_pose_w_replanning_and_recovery.xml`**: 단일 목표 지점으로 이동하며 경로를 계획하고 복구 동작을 수행하는 Behavior Tree.

### Launch 파일
- **`bringup_launch.py`**: 로봇의 전체 시스템을 실행하는 Launch 파일.
- **`localization_launch.py`**: 로봇의 위치 추정을 위한 Launch 파일.
- **`navigation_launch.py`**: 내비게이션을 실행하는 Launch 파일.
- **`rviz_launch.py`**: RViz를 실행하여 로봇의 상태를 시각화하는 Launch 파일.
- **`slam_launch.py`**: SLAM(Simultaneous Localization and Mapping)을 실행하는 Launch 파일.
- **`tetra_navigation.launch.py`**: 내비게이션과 관련된 모든 설정을 포함한 메인 Launch 파일.

### 매핑 및 파라미터 파일
- **Maps**:
  - `office.yaml`, `office.pgm`: 사무실 환경의 맵 파일.
  - `71052860-0627-11f0-93f0-13ab0628bab1.yaml`, `71052860-0627-11f0-93f0-13ab0628bab1.pgm`: 특정 환경의 맵 파일.
- **Params**:
  - `amcl_localization.yaml`: 위치 추정을 위한 AMCL 파라미터 파일.
  - `navigation.yaml`: 내비게이션 설정을 위한 파라미터 파일.

### RViz 설정
- **`tetra_navigation2.rviz`**: RViz에서 로봇의 상태를 시각화하기 위한 설정 파일.

## 사용 방법
1. 내비게이션 실행:
   ```bash
   ros2 launch tetra_navigation2 tetra_navigation.launch.py
   ```
2. RViz 실행:
   ```bash
   ros2 launch tetra_navigation2 rviz_launch.py
   ```
3. SLAM 실행:
   ```bash
   ros2 launch tetra_navigation2 slam_launch.py
   ```

### 하향 45° RealSense와 MPPI로 실차 주행

[실행 가이드](../RUN.md)의 세 터미널을 사용합니다. `tetra_navigation.launch.py`에서 `profile:=mppi_45`를 지정하면 `params/navigation.yaml`의 실차 설정에 `params/mppi_45.yaml`을 적용합니다. 후자는 일부 파라미터만 담고 있으므로 단독으로 `params_file`에 넘기지 않습니다.

| 항목 | 기본 실행 | `profile:=mppi_45` |
|---|---|---|
| FollowPath | DWB | MPPI Q, DiffDrive, 20 Hz, 500개 후보, 100 × 0.05초 |
| 로컬 지도 | 5 × 5 m, 스캔과 뎁스 | 5 × 5 m, 스캔과 뎁스 |
| 글로벌 지도 | 정적 지도, 스캔, 뎁스 | 정적 지도, 스캔 |
| Collision Monitor | 스캔 | 스캔과 필터링한 뎁스 |

MPPI는 전진 0.30 m/s, 회전 1.0 rad/s 이내의 명령을 계산합니다. 기존 속도 평활화, 감속 영역과 정지 영역을 거칩니다. 실차에서는 Collision Monitor가 낮은 상자를 감지하면 감속하거나 정지할 수 있어 가상 주행의 시간과 궤적이 달라질 수 있습니다.

MPPI 프로필의 `nav_sensor_guard`가 `/cmd_vel_monitored`를 받아 `/cmd_vel_nav2`로 전달합니다. 라이다나 필터링된 뎁스가 끊기면 새 명령을 0으로 바꿉니다. 센서 시간 한도는 `collision_monitor.source_timeout`을 공유합니다. 출력이 끊긴 경우에는 별도로 모터 드라이버가 마지막 Nav2 주행 명령을 0.5초 뒤 폐기합니다. 수동 입력과 도킹 입력은 이 센서 검사 경로를 거치지 않습니다.

### 정지 상태에서 깊이 장애물 확인

RealSense를 켠 bringup을 유지하고 별도 터미널에서 `ros2 launch tetra_navigation2 depth_costmap_test.launch.py`를 실행합니다.
RViz의 Fixed Frame을 `base_footprint`로 설정하고 Map 표시의 토픽을 `/depth_test/costmap`, Color Scheme을 `costmap`으로 선택합니다.
RViz에서 `PointCloud2`로 `/camera1/depth/obstacle_points`를 추가하면 장애물 등록에 쓰는 점을 볼 수 있습니다. 필터는 높이 5~70cm, 카메라 거리 1.5m 이내의 점 중 반경 2cm 안에 다른 점이 3개 이상 있는 점을 남깁니다. 반경과 이웃 수는 `params/navigation.yaml`의 `depth_obstacle_filter`에서 조정합니다. 장애물 삭제에는 바닥 점이 포함된 기존 `/camera1/depth/color/points`를 사용합니다.
차체를 정지한 채 낮은 물체를 놓았다가 치워서 장애물 셀이 표시되고 지워지는지 확인합니다. 시험용 지도는 차체 기준으로 고정되므로 주행 전에는 시험 런치를 종료합니다.

## 참고
- ROS2 내비게이션2 공식 문서: [https://navigation.ros.org/](https://navigation.ros.org/)
- ROS2 공식 문서: [https://docs.ros.org/en/foxy/](https://docs.ros.org/en/foxy/)
