# 가상 UR5 Push-T와 IMLE-VLA 오프라인 추론

[처음으로](../README.md)　/　[연구 과정](../STORY.md)　/　[후속 학습](../simulation/README.md)

공개된 IMLE-VLA LIBERO 모델을 추가 학습 없이 UR5 Push-T에 쓸 수 있는지, 실물 로봇을 움직이기 전에 시뮬레이션 장면으로 확인했습니다.

## 결론

**공개 LIBERO 모델은 추가 학습 없이는 UR5 Push-T에 쓸 수 없다고 판단했습니다.**

- **원래 장면에서도 답이 크게 틀렸습니다.** 손가락이 블록에 닿은 순간 필요한 이동은 왼쪽 30 mm인데, 모델은 0.5초 동안 왼쪽 253 mm, 아래 84 mm를 움직이려 했습니다. 손끝은 이미 책상 위 약 1 cm에 있었습니다.
- **맞은 왼쪽 방향도 블록을 보고 정한 답으로 볼 수 없습니다.** 장면의 좌우를 뒤집어 정답이 오른쪽이 되어도 모델은 왼쪽으로 가겠다고 답했습니다.

![손가락이 블록에 닿은 순간의 정답 방향과 모델의 답](../assets/push-t-inference-recorded.png)

초록 화살표는 정답 방향이며 길이에는 의미가 없습니다. 빨간 화살표는 모델이 다음 0.5초 동안 움직이려 한 수평 이동이고, 아래로 내려가려 한 이동은 그림에 나타나지 않습니다.

## 어떤 모델인가

IMLE-VLA 저자들이 공개한 가중치 가운데 LIBERO로 학습한 `imle_vla_libero_h10_overall`을 사용했습니다. 2026년 12월 14일 기준 [공개 가중치](https://huggingface.co/kinster/IMLE-VLA)는 두 종류이고, Push-T나 UR5로 학습한 것은 없습니다.

| 공개 모델 | 학습 데이터 | 로봇 | 이 실험 |
|---|---|---|---|
| LIBERO | 시뮬레이션 작업 40개 | Franka | 사용 |
| DROID | 실제 로봇의 물체 조작 기록 | Franka | 시험하지 않음. 출력이 Franka의 관절 7개에 대한 동작이라 UR5에 바로 연결할 수 없음 |

따라서 이 결과는 IMLE-VLA라는 방법이 Push-T를 할 수 없다는 뜻이 아니라, LIBERO로만 학습한 공개 모델이 처음 보는 UR5 Push-T에 일반화하지 못했다는 뜻입니다.

## 무엇을 했나

1. MuJoCo에서 UR5와 손가락을 닫은 Robotiq 2F-85가 T 블록을 약 30 mm 미는 시연 하나를 만들었습니다. **이 움직임은 모델이 아니라 미리 짠 프로그램이 만들었습니다.**
2. 시연의 몇 순간을 골라 외부 카메라 영상, 손목 카메라 영상, 손끝 위치·방향, 영어 지시문을 모델에 넣었습니다.
3. 모델이 답한 다음 10개 동작(0.5초)의 이동을 정답 방향과 비교했습니다. 모델의 답으로 로봇을 움직이지는 않았습니다.

모델이 학습한 LIBERO의 입력 형식에 맞추기 위해 좌표 원점을 옮기고, 손 방향을 LIBERO의 손 좌표계로 나타내고, 영상을 256×256으로 줄여 좌우를 뒤집었습니다([`libero_input.py`](push_t/libero_input.py)).

## 결과

지시문이 `push the red block to the green area`일 때 좌우 방향 이동입니다. 값의 범위는 여러 순간의 평균(각 16회 추론)입니다.

| 입력 | 장면 | 정답 | 모델의 답 |
|---|---|---|---|
| 기록한 영상 그대로 | 원래 장면 | 왼쪽 | 왼쪽 175~274 mm |
| 기록한 영상 그대로 | 좌우를 뒤집은 장면 | **오른쪽** | **왼쪽** 75~127 mm |
| 카메라와 손을 LIBERO처럼 배치 | 원래 장면 | 왼쪽 | 왼쪽 222~294 mm |
| 카메라와 손을 LIBERO처럼 배치 | 좌우를 뒤집은 장면 | **오른쪽** | **왼쪽** 275~322 mm |

- 지시문 3가지를 포함한 60가지 조건 모두에서 왼쪽이라고 답했습니다. 뒤집은 장면 30가지는 전부 정답과 반대입니다. 전체 값은 [`offline_inference.csv`](push_t/results/offline_inference.csv)에 있습니다(`y`의 +가 로봇 기준 왼쪽).
- 필요한 이동은 최대 30 mm인데, 블록에 닿은 순간의 답(253 mm)은 그 8배가 넘습니다.
- 기록한 영상을 넣었을 때는 손끝이 책상 위 약 1 cm인 순간에도 아래로 70~95 mm 내려가려 했습니다. **이 출력을 실물 로봇에 그대로 보내면 책상과 충돌할 수 있습니다.**

![카메라와 손을 LIBERO처럼 배치한 장면의 정답 방향과 모델의 답](../assets/push-t-inference-libero-view.png)

### 입력을 잘못 넣은 것은 아닌가

같은 변환 코드로 모델이 원래 학습한 LIBERO 작업 `push the plate to the front of the stove`를 실행해 확인했습니다.

| 영상 | 성공 |
|---|---|
| 학습 때처럼 좌우를 뒤집음 | 3 / 3 |
| 뒤집지 않음 | 0 / 3 |

모델과 입력 변환은 정상이고, 이 모델이 학습한 LIBERO 작업 40개에는 Push-T도 UR5도 없습니다. 미는 작업은 위의 접시 밀기 하나뿐입니다.

## 아직 확인하지 않은 것

- 모델이 직접 로봇을 움직이며 미는 시험은 하지 않았습니다. 따라서 위 결과는 성공률이 아니라 예측 방향에 대한 결과입니다.
- 블록 배치 하나만 시험했습니다. 블록을 치우거나 블록만 옮긴 장면은 시험하지 않았습니다.
- 공개 가중치 중 EMA가 아닌 가중치를 사용했습니다.
- 블록 질량(0.5 kg)과 마찰(0.4), 손목 카메라의 위치와 시야각은 실측값이 아닌 가정입니다.

## 후속 연구

이 결과를 바탕으로 [MuJoCo에서 시연을 생성하고 세 라운드 추가 학습](../simulation/README.md)했습니다. 아래 코드는 초기 고정 장면의 시연 기록과 오프라인 추론용입니다. [검증 코드](push_t/verify_episode.py)는 목표 방향으로 10 mm 이상 움직였는지 검사합니다. 후속 학습의 최종 위치 오차 10 mm 이내 조건과 구분합니다.

## 실행

MuJoCo 3.8, robosuite 1.4(2F-85 모델), ROS 2 Jazzy의 `ur_description`, 그리고 [IMLE-VLA](https://github.com/kianhk6/IMLE-VLA)의 `lerobot` 환경에서 실행했습니다. 추론은 NVIDIA TITAN RTX 24 GB에서 했습니다.

```bash
# 시연 기록: ~/ur5-runs/push_t/<episode_id>/에 저장하고 바로 검증
python sim/push_t/run_episode.py --episode-id demo

# 오프라인 추론: 체크포인트 위치는 --checkpoint로 지정
python sim/push_t/offline_inference.py ~/ur5-runs/push_t/demo

# 결과를 창으로 보기 (한글 글꼴 Noto Sans CJK 필요)
python sim/push_t/show_inference.py ~/ur5-runs/push_t/demo_offline_inference

# LIBERO 접시 밀기로 모델과 입력 변환 확인
python sim/push_t/check_libero.py

# 테스트
pytest sim/push_t
```

장면 설정은 [`fixed_scene.json`](push_t/fixed_scene.json)에 있습니다. 시연에는 단계마다 손목·외부 영상, 손끝 자세, 블록 자세, 적용한 관절 목표가 함께 저장됩니다.
