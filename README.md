<div align="center">

# IMLE-VLA로 UR5 Push-T

**공개 IMLE-VLA 모델을 추가 학습해 실물 UR5가 T자 블록을 목표 자리로 밀게 하는 프로젝트**

[시뮬레이션 학습](simulation/README.md) ·
[공개 모델 추론](sim/README.md) ·
[실험 장비](hardware/README.md) ·
[IMLE-VLA 논문](https://arxiv.org/abs/2609.10915)

<a href="simulation/videos/push_t_demos_grid.mp4?raw=true"><img src="simulation/assets/push_t_demos_grid.gif" width="420" alt="시뮬레이션 속 UR5가 T자 블록을 목표로 미는 시연 9개"></a>

<sub>시뮬레이션 시연 9개 · 큰 화면은 외부 카메라, 오른쪽 위 작은 화면은 손목 카메라</sub>

</div>

손목 카메라와 삼각대에 고정한 외부 카메라를 써서, UR5 + Robotiq 2F-85가 T자 블록을 목표 위치와 방향으로 밀도록 합니다. IMLE-VLA의 공개 가중치에서 시작해 두 카메라 영상과 UR5의 손끝 상태로 다음 움직임을 예측합니다. 공개 모델은 그대로는 Push-T를 하지 못해서, 먼저 MuJoCo 시뮬레이션에서 시연을 만들어 추가 학습하고 있습니다.

## 진행 상황

```mermaid
flowchart LR
    A["공개 모델 확인<br/>그대로는 못 함"] --> B["시뮬레이션 시연<br/>약 10,000개"]
    B --> C["추가 학습<br/>1단계 · 1라운드"]
    C --> D["2라운드<br/>실패 장면 + 실물 맞춤"]
    D --> E["실물 UR5 시험<br/>0/7 · 0/3"]
    E --> F["3라운드<br/>누르기 고치기"]
    F -.-> G["실물 시험<br/>12-21"]
```

| | 단계 | 결과 |
| :-: | --- | --- |
| ✅ | 공개 모델 확인 | LIBERO 모델은 추가 학습 없이 Push-T를 하지 못함 ([자세히](sim/README.md)) |
| ✅ | 실험 장비 | 손목 카메라 마운트 설계와 출력, 외부 카메라 배치, 연구실 사진 |
| ✅ | 시뮬레이션 장면 | 가상 UR5 + 2F-85, 두 카메라, 자동 전문가, 자동 합격 검사 |
| ✅ | 시연 만들기 | 약 10,000개, 모두 같은 기준으로 자동 검사 |
| ✅ | 1라운드 학습 | 성공률 **8.5% → 28%** (학습에 쓰지 않은 배치, 200번) |
| ✅ | 2라운드 학습 | 실패 장면 시연과 실물에 맞춘 시뮬레이터 시연으로 77,000걸음. 실물 배치 성공 0/50 → **59/200** |
| ✅ | 실물 UR5 시험 | 1라운드 모델 0/7 (블록 위에서 맴돎), 2라운드 40,000 0/3 (블록을 위에서 누르다 정지) ([자세히](simulation/RESULTS.md#7-실물-ur5-시험)) |
| 🔄 | 3라운드 학습 | T자 블록 위를 누르면 실패라는 것을 가르치는 두 방법(A: 이어받기 시연, B: + 벌점)을 비교 중 ([자세히](simulation/RESULTS.md#8-누르면-실패-시험과-3라운드)) |
| ⬜ | 실물 UR5 다시 시험 | 12-21 |

> [!NOTE]
> 실물 시험 두 번 말고는 모두 시뮬레이션 결과입니다. **성공**은 블록이 목표에서 10 mm, 5° 안에 들어와 멈춘 경우이고, 처음부터 같은 기준을 씁니다.

## 시뮬레이션 학습

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="simulation/assets/round1_checkpoints-dark.svg">
  <img src="simulation/assets/round1_checkpoints-light.svg" alt="1라운드 저장본별 성공 수. 20,000걸음부터 학습 전 모델보다 높아지고, 24,000과 36,000이 가장 높다.">
</picture>

모든 시연을 섞어 40,000걸음 학습한 1라운드에서, 저장본 10개를 학습에 쓰지 않은 배치로 직접 시험해 가장 좋은 것을 골랐습니다.

| | 학습 전 (1단계 모델) | 1라운드 36,000 (선택) |
| --- | --- | --- |
| 성공 (200번) | 17 (8.5%) | **56 (28%)** |
| 겹침 (1이면 완전히 겹침) | 0.269 | **0.395** |

- **실행 방법이 크게 중요합니다.** 계획 8개를 뽑아 서로 비슷하면 길게, 다르면 짧게 실행하는 "확신 정도" 방식이 기본 방식보다 성공이 훨씬 많습니다.
- **마지막 저장본이 가장 좋지는 않았습니다.** 예측 오차는 꾸준히 줄었지만 실제 성적은 오르내렸습니다.
- **가장 큰 약점은 각도입니다.** 블록을 가까이 가져가도 각도가 15-37° 틀어진 경우가 많아, 회전 연습과 멈추기 시연을 따로 만들었습니다.

학습 방식, 저장본별 결과, 시연 영상은 [시뮬레이션 학습 문서](simulation/README.md)에 있습니다.

## 공개 모델로 추론해 본 결과

**공개된 IMLE-VLA LIBERO 모델은 추가 학습 없이는 UR5 Push-T에 쓸 수 없다고 판단했습니다.** 30 mm만 밀면 되는 순간에 253 mm를 움직이려 했고, 장면의 좌우를 뒤집어 정답이 반대가 되어도 똑같이 왼쪽으로 가겠다고 답했습니다.

<img src="assets/push-t-inference-recorded.png" width="820" alt="원래 장면과 좌우를 뒤집은 장면에서 정답 방향과 모델의 답">

초록은 정답 방향, 빨강은 모델의 답입니다. 저장한 장면에 대한 예측만 본 결과이며, 방법과 한계는 [공개 모델 추론 문서](sim/README.md)에 있습니다.

## 카메라 마운트

UR5에 장착한 Robotiq 2F-85 그리퍼에 Arducam B044601 카메라를 다는 마운트입니다. 파일명을 누르면 GitHub의 3D 뷰어로 열립니다.

| 앞 클램프 (20°) | 하단 클램프 | 뒤쪽 프레임 |
| :-: | :-: | :-: |
| <img src="assets/mount-front-clamp-35mm.png" width="260" alt="20° 기울인 앞 클램프 3D 모델"> | <img src="assets/mount-lower-clamp.png" width="260" alt="하단 클램프 3D 모델"> | <img src="assets/mount-rear-frame-35mm.png" width="260" alt="뒤쪽 프레임 3D 모델"> |
| [`front_clamp_35mm_tilt20_inward_flat.stl`](hardware/camera-mount/stl/front_clamp_35mm_tilt20_inward_flat.stl) | [`lower_clamp.stl`](hardware/camera-mount/stl/lower_clamp.stl) | [`rear_frame_35mm.stl`](hardware/camera-mount/stl/rear_frame_35mm.stl) |

부품 크기, 로봇·카메라·서버 사양, 연구실 사진은 [실험 장비 문서](hardware/README.md)에 있습니다.

## 레포지토리 구조

```text
.
├── simulation/              # 시뮬레이션 시연과 추가 학습
│   ├── HOW_TRAINING_WORKS.md    # 시연 만들기부터 학습·시험까지
│   ├── RESULTS.md               # 저장본별 시험, 실행 방법 비교
│   ├── DEMO_HISTORY.md          # 시연 버전과 문제 기록
│   ├── videos/                  # 시연 영상 (3 × 3 바둑판)
│   └── assets/                  # 미리보기와 그래프
├── sim/                     # 공개 모델 추론 시험
├── hardware/                # 장비 사양, 카메라 배치, 연구실 사진
│   └── camera-mount/stl/        # 3D 프린팅용 부품
└── assets/                  # 문서용 그림
```

## 공개 예정 자료

- [ ] 3라운드 학습 결과와 최종 평가 (한 번도 쓰지 않은 배치 1950-1999번)
- [ ] 학습한 모델로 미는 시뮬레이션 영상
- [ ] 실물 UR5 시험 결과

## 사용한 프로젝트

- **IMLE-VLA** · [논문](https://arxiv.org/abs/2609.10915) · [코드](https://github.com/kianhk6/IMLE-VLA) · [체크포인트](https://huggingface.co/kinster/IMLE-VLA) · [프로젝트 페이지](https://kianhk6.github.io/IMLE-VLA/)
- **MuJoCo** · [물리 시뮬레이터](https://github.com/google-deepmind/mujoco)
- **LeRobot** · [학습 데이터 형식과 학습 코드](https://github.com/huggingface/lerobot)
