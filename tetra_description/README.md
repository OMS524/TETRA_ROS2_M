# TETRA DS4-M description

기본 모델은 AIRO-lab/tetra_pkg의 실물 DS4 모델입니다. 하부·상부 본체, 구동 바퀴 2개,
후방 캐스터 2개는 `meshes/ds4_m/`에서, 전방 카메라와 브라켓 조립체는
`meshes/cambrk_assy_45.STL`에서 로드합니다.
[원본 출처와 파일 대응](meshes/ds4_m/README.md)을 참고하세요.

```bash
ros2 launch tetra_description tetra_description.launch.py
```

`lidar_x/y/z`와 `lidar_roll/pitch/yaw`로 A2M12 장착 위치를 지정합니다.
단위는 m / rad이며 `base_link` 기준입니다. 기본 위치 `(0.1372, 0, 0.142)`와
회전 `(3.14, 3.14, 0)`은 직접 받은 선배 파일의 `laser_joint`와 같습니다.
A2M12의 실제 브래킷을 새로 측정한 값은 아닙니다.

`urdf/tetra.xacro`가 기본 진입점이고 `base.urdf.xacro`가 DS4 본체·바퀴를 정의합니다.
기존 카메라 노드와의 호환을 위해 `camera` 프레임 이름은 유지했습니다.
`base_footprint`의 시각화 직사각형은 Nav2의 DS4 영역(x -0.490~0.240, y ±0.260 m)과 같습니다.

전방 브라켓은 제조사 ROS 2 M 상판(`meshes/platform_body.stl`)에서 측정한 두 구멍의
평면 좌표(x 108.55 mm, y ±49.60 mm)와 현재 DS4-M 조립 모델의 상판 윗면(z 236 mm)에 맞췄습니다.
이 윗면은 `platform_body_lower.stl`에 포함된 6 mm 두께의 덮개입니다.
세 좌표는 모두 `base_link` 기준입니다. DS4-M STL 자체에는 해당 구멍이 생략되어 있습니다.
`camera_bracket_link`의 원점은 상판 체결 구멍 두 개의 중점입니다. 오른쪽 원형 구멍(지름 5.5 mm)을
상판 오른쪽 구멍과 동심으로 맞추면 왼쪽 볼트 축은 장공(15.5 × 5.5 mm)의 중심에서 왼쪽으로 0.13 mm에 놓입니다.
`camera1_link`와 깊이 광학 프레임의 원점은 `base_link` 기준 (170.48, 17.37, 327.22) mm입니다.
조립체의 카메라 금속 전면에서 광축을 따라 4.3 mm 안쪽에 해당하며, 광축은 전방 아래 45°를 향합니다.
실물에서 보정한 외부 파라미터는 아직 없습니다.

`scripts/visualize_tetra_tf.sh`를 실행하면 RViz에 `base_link`와 `camera1_depth_optical_frame`이 표시됩니다.
깊이 영상에서 빨간 X축은 화면 오른쪽, 초록 Y축은 화면 아래쪽, 파란 Z축은 렌즈가 바라보는 방향입니다.
미리보기는 D435i의 공칭 깊이 TF를 사용하며, 실물 bringup에서는 RealSense 드라이버가 이 TF를 발행합니다.

상위 `meshes/`에 남은 DS5-M 파일과 `urdf/tetra_bak.xacro`는 기본 실행에서 사용하지 않습니다.
설치·빌드·주행 명령과 검증 방법은 [루트 README](../README.md)를 참고하세요.
