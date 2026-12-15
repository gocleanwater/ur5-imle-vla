# IMLE-VLA를 활용한 실물 UR5 Push-T

<p align="center">
  <img src="simulation/assets/push_t_demos_grid.gif" width="560" alt="시뮬레이션 시연 9개를 3×3으로 모은 영상">
</p>

손목 카메라와 삼각대에 고정한 외부 카메라를 사용해, 실물 UR5가 T자 블록을 목표 위치와 방향으로 밀도록 하는 프로젝트입니다. IMLE-VLA의 공개 가중치에서 시작해 두 카메라 영상과 UR5의 손끝 상태로 다음 움직임을 예측합니다. 공개 모델은 그대로는 Push-T를 하지 못해서(아래 [공개 모델로 추론해 본 결과](#공개-모델로-추론해-본-결과)), Push-T 시연으로 추가 학습하고 있습니다.

지금은 **MuJoCo 시뮬레이션**(가상 UR5 + Robotiq 2F-85)에서 시연을 만들고 학습하는 단계입니다. 실물 로봇 시험은 아직 하지 않았습니다.

[실험 장비](hardware/README.md) · [공개 모델 추론](sim/README.md) · [학습 방식](simulation/HOW_TRAINING_WORKS.md) · [결과](simulation/RESULTS.md) · [시연 버전 기록](simulation/DEMO_HISTORY.md) · [IMLE-VLA 논문](https://arxiv.org/abs/2609.10915)

## 지금까지 알게 된 것

| | 내용 |
| --- | --- |
| 🎯 **실행 방법** | 같은 모델이라도 "확신 정도" 방식으로 실행하면 성공이 **200번 중 1번 → 17번**으로 늘어납니다. 계획 8개를 한 번에 뽑아 서로 비슷하면 길게, 다르면 짧게 실행하는 방식입니다. 계산 시간은 거의 같습니다 (165 → 167 ms). |
| 🔄 **가장 큰 약점** | 블록을 목표 10 mm 안까지 가져가도 **각도가 15-37° 틀어진** 경우가 대부분입니다. 그래서 회전 연습 시연과 멈추기 시연을 새로 만들었습니다. |
| 📉 **오차 ≠ 성공** | 학습할수록 예측 오차는 줄지만(17.1 → 9.3 mm) 실제로 미는 성적은 저장본마다 오르내립니다. 지금까지는 1라운드 24,000걸음 저장본이 가장 좋습니다 (기본 10스텝 50번 중 7번, 같은 시험에서 1단계 모델은 0.5%). 그래서 마지막 저장본이 아니라, 시뮬레이터에서 직접 시험해 가장 좋은 저장본을 고릅니다. |
| 🤏 **작은 모델과 비교** | 같은 시연으로 처음부터 학습한 Diffusion Policy는 가장 좋을 때 50번 중 4번 성공으로, 큰 모델보다 낮습니다. |

자세한 숫자는 [결과 문서](simulation/RESULTS.md)에 있습니다. 성공 기준은 블록이 목표에서 **10 mm, 5° 안에 멈추는 것**이며, 처음부터 같은 기준을 씁니다.

## 진행 상황

| 단계 | 상태 |
| --- | --- |
| 시뮬레이션 장면, 카메라, 자동 전문가 | ✅ 완료 |
| 시연 만들기 (v3 2,000개 + 목표 근처, 실패 장면, 연구실 배경 등) | ✅ 약 10,000개, 모두 자동 검증 |
| 1단계 학습 (v3 1,900개, 12,000걸음) | ✅ 완료 |
| 실행 방법 비교 (6가지 × 200번) | ✅ 완료 → 확신 정도 방식 채택 |
| 1라운드 학습 (모든 시연, 40,000걸음) | ⏳ 90% (36,000걸음), 저장본 시험 중 |
| 마무리 실력 비교 A~E (천천히, 손끝 힘, 멈추기, 회전 연습) | ⏳ 학습 끝, 시험 중 |
| 비교용 작은 모델 (Diffusion Policy, 100,000걸음) | ✅ 완료 |
| 2라운드 학습 (1라운드 모델의 실패 장면에서 만든 시연) | 예정 (실패 장면 이어받기 프로그램 준비 끝) |
| 실물 UR5 시험 | 예정 |

## 공개 모델로 추론해 본 결과

**공개된 IMLE-VLA LIBERO 모델은 추가 학습 없이는 UR5 Push-T에 쓸 수 없다고 판단했습니다.** 30 mm만 밀면 되는 순간에 253 mm를 움직이려 했고, 장면의 좌우를 뒤집어 정답이 반대가 되어도 똑같이 왼쪽으로 가겠다고 답했습니다. 이 모델의 학습 작업에는 Push-T와 UR5가 없습니다. 저장한 장면에 대한 예측만 본 결과이며, 모델로 로봇을 직접 움직인 시험은 아닙니다.

<img src="assets/push-t-inference-recorded.png" width="820" alt="원래 장면과 좌우를 뒤집은 장면에서 정답 방향과 모델의 답">

초록은 정답 방향, 빨강은 모델의 답입니다. 방법과 한계, 실행 방법은 [시뮬레이션과 추론 결과](sim/README.md)에 있습니다.

## 시연 영상

모두 자동 전문가 프로그램의 시연이며, 학습한 모델의 동작이 아닙니다. 큰 화면은 외부 카메라, 오른쪽 위 작은 화면은 손목 카메라입니다. 미리보기를 누르면 실제 속도 영상(mp4)이 열립니다.

| 기본 시연 (v3) | 천천히 마무리 (B) |
| :-: | :-: |
| <a href="simulation/videos/push_t_demos_grid.mp4"><img src="simulation/assets/push_t_demos_grid.gif" width="400" alt="기본 시연"></a> | <a href="simulation/videos/push_t_slow_demos_grid.mp4"><img src="simulation/assets/push_t_slow_demos_grid.gif" width="400" alt="천천히 마무리 시연"></a> |
| 배경, 조명, 카메라, 마찰, 무게를 시연마다 무작위로 | 목표 3 cm 안에서는 1.5 cm/s로 천천히 |
| **멈추기 (D)** | **회전 연습 (E)** |
| <a href="simulation/videos/push_t_stop_demos_grid.mp4"><img src="simulation/assets/push_t_stop_demos_grid.gif" width="400" alt="멈추기 시연"></a> | <a href="simulation/videos/push_t_rotate_demos_grid.mp4"><img src="simulation/assets/push_t_rotate_demos_grid.gif" width="400" alt="회전 연습 시연"></a> |
| 이미 맞춰진 블록은 건드리지 않고 기다리기 | 위치는 맞고 각도만 틀어진 블록 돌리기 |

**학습한 모델이 실패하는 모습 (1단계 모델)** · 블록을 목표 가까이 가져가지만 각도를 맞추지 못하거나 다시 밀어 버립니다.

<a href="simulation/videos/push_t_failures_stage1.mp4"><img src="simulation/assets/push_t_failures_stage1.gif" width="300" alt="1단계 모델의 실패 장면"></a>

## 카메라 마운트

UR5에 장착한 Robotiq 2F-85 그리퍼에 Arducam B044601 카메라를 다는 마운트입니다. 파일명을 누르면 GitHub의 3D 뷰어로 열립니다.

| 앞 클램프 (20°) | 하단 클램프 | 뒤쪽 프레임 |
| :-: | :-: | :-: |
| <img src="assets/mount-front-clamp-35mm.png" width="260" alt="20° 기울인 앞 클램프 3D 모델"> | <img src="assets/mount-lower-clamp.png" width="260" alt="하단 클램프 3D 모델"> | <img src="assets/mount-rear-frame-35mm.png" width="260" alt="뒤쪽 프레임 3D 모델"> |
| [`front_clamp_35mm_tilt20_inward_flat.stl`](hardware/camera-mount/stl/front_clamp_35mm_tilt20_inward_flat.stl) | [`lower_clamp.stl`](hardware/camera-mount/stl/lower_clamp.stl) | [`rear_frame_35mm.stl`](hardware/camera-mount/stl/rear_frame_35mm.stl) |

부품 크기, 로봇·카메라·서버 사양, 연구실 사진은 [실험 장비 문서](hardware/README.md)에 있습니다.

## 폴더 구성

```
├── hardware/            실험 장비 사양, 카메라 배치, 마운트 STL, 연구실 사진
├── sim/                 공개 모델 추론 시험 (장면, 실행 방법, 결과)
├── simulation/
│   ├── HOW_TRAINING_WORKS.md   시연 만들기부터 학습·시험까지의 흐름
│   ├── RESULTS.md              학습 오차, 시험 성공률, 실행 방법 비교
│   ├── DEMO_HISTORY.md         시연 버전마다 바꾼 이유와 문제 기록
│   └── videos/                 시연 영상 (3 × 3 바둑판)
└── assets/              README에 쓰는 그림
```

## 사용한 프로젝트

- **IMLE-VLA** · [논문](https://arxiv.org/abs/2609.10915) · [코드](https://github.com/kianhk6/IMLE-VLA) · [체크포인트](https://huggingface.co/kinster/IMLE-VLA) · [프로젝트 페이지](https://kianhk6.github.io/IMLE-VLA/)
- **MuJoCo** · 시뮬레이터 · **LeRobot** · 학습 데이터 형식
