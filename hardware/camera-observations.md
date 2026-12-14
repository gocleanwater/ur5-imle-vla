# 실물 UR5 Push-T 카메라 관측

[실험 장비](README.md)

## 카메라 배치

![그리퍼 쪽 손목 카메라와 작업대 바깥 삼각대 카메라가 블록을 보는 배치](../assets/camera-placement.png)

배치 개념도입니다. 외부 카메라의 위치와 각도는 설치하면서 정합니다.

| 관측 | 장착 계획 | 화면에 담을 내용 |
| --- | --- | --- |
| 손목 (wrist) | Arducam B044601을 [출력용 브래킷](camera-mount/stl/)으로 Robotiq 2F-85 쪽에 장착 | 그리퍼 끝, T자 블록, 접촉 부근 |
| 외부 (scene) | 작업대 바깥의 삼각대에 고정. 위치와 각도는 설치하면서 결정 | 작업 영역, 목표 영역, 블록과 로봇팔의 움직임 |

## 두 영상을 한 관측으로 묶기

![손목과 외부 영상이 Ubuntu 서버에서 시간 기준으로 짝을 이루고 IMLE-VLA에 전달되는 흐름](../assets/camera-observation-flow.png)

1. Ubuntu 서버의 V4L2 장치에서 손목과 외부 카메라를 구분합니다. 고유한 장치 ID가 있으면 `/dev/v4l/by-id/`를 쓰고, 동일 모델 또는 식별자 중복으로 구분이 어려우면 USB 포트 기준인 `/dev/v4l/by-path/`를 사용합니다.
2. 각 스트림의 프레임과 타임스탬프를 별도로 받습니다. 두 타임스탬프는 비교 가능한 동일 시간 기준을 사용합니다.
3. 시간 차이가 가장 작은 두 프레임을 한 관측으로 묶고, 각 타임스탬프와 프레임 간 차이도 기록합니다. 공유 시야에서 움직이는 물체를 찍어 스트림 역할과 시간 차이를 확인합니다.

## IMLE-VLA 입력 매핑

| 관측 | 실물 실험 경로 · DROID/openpi | LIBERO/LeRobot |
| --- | --- | --- |
| 외부 (scene) | `observation/exterior_image_1_left` | `observation.images.image` |
| 손목 (wrist) | `observation/wrist_image_left` | `observation.images.image2` |

DROID 공개 클라이언트는 RGB `uint8` 프레임을 원본 종횡비에 맞춰 패딩해 `224 × 224 × 3`으로 전달합니다. LIBERO 체크포인트에 설정된 이미지 특징의 크기는 `3 × 256 × 256`입니다. 각 실행 경로의 전처리를 적용합니다. [DROID 공개 클라이언트](https://github.com/kianhk6/IMLE-VLA/blob/main/openpi/examples/droid/main.py) · [LIBERO 카메라 설정](https://github.com/kianhk6/IMLE-VLA/blob/main/lerobot/src/lerobot/envs/configs.py)

## 두 카메라 동시 캡처

현재 USB 연결에서 Ubuntu 서버가 Arducam 두 대를 인식했습니다. 두 장치의 영상 노드 `/dev/video0`와 `/dev/video2`를 동시에 열어 MJPG 640 × 480, 요청 30 fps로 6초간 읽었습니다. 장착한 뒤에는 각 카메라의 렌즈를 차례로 가려 손목·외부 역할을 확인하고, 해당 USB 포트의 `by-path` 경로를 기록합니다.

| 항목 | 측정 결과 |
| --- | --- |
| 두 스트림 수신 | 각각 171프레임, OpenCV 읽기 실패 0회 |
| 관측 프레임률 | 각 28.5 fps |
| 가까운 프레임끼리 비교한 서버 읽기 완료 시각 차이 | 중앙값 7.92 ms, 95백분위수 8.31 ms, 최대 9.53 ms |

프레임 시각은 서버에서 OpenCV 읽기가 끝날 때 기록했습니다. 위 수치는 현재 구성에서 두 스트림을 짝지을 때 관측한 시각 차이입니다. **카메라 센서의 노출 시각 차이, USB 연장선의 지연, 촬영부터 모델 입력까지 걸리는 전체 시간은 측정하지 않았습니다.**

USB 연장선을 포함한 최종 구성에서는 같은 해상도와 프레임률로 프레임 수, 읽기 실패, 프레임 간격과 두 스트림의 시간 차이를 다시 측정합니다. 두 카메라가 함께 보는 위치에서 LED 점멸이나 빠른 움직임을 기록하면 같은 장면 변화가 각 영상에 몇 프레임 차이로 나타나는지도 비교할 수 있습니다.

## 모델 연결 확인 상태

- 공개 DROID 이미지 전처리는 테스트 이미지 두 장으로 크기, 데이터 타입, RGB 채널 순서를 확인했습니다.
- DROID 정책의 로봇 상태는 Franka 팔 관절각 7개와 그리퍼 위치를 사용합니다. UR5의 상태 입력과 행동 명령 매핑은 별도 검토 항목입니다. [DROID 정책 입력 코드](https://github.com/kianhk6/IMLE-VLA/blob/main/openpi/src/openpi/policies/droid_policy.py)
