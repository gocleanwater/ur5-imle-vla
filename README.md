<div align="center">

# Franka → UR5 궤적 전이

**IMLE-VLA 정책이 만든 Franka의 손끝 궤적을 UR5로 옮기는 실험**

[시뮬레이션과 데이터](simulation/README.md) ·
[실험 장비](hardware/README.md) ·
[IMLE-VLA 논문](https://arxiv.org/abs/2609.10915)

<a href="simulation/franka/videos/libero-goal-05-plate-push.mp4?raw=true"><img src="assets/previews/libero-goal-05-plate-push.gif" width="320" alt="시뮬레이션 속 Franka가 접시를 스토브 앞으로 미는 장면"></a>

<sub>LIBERO Goal 05 · 접시를 스토브 앞으로 밀기 · 시뮬레이션 1배속</sub>

</div>

공개 IMLE-VLA 정책이 시뮬레이션에서 만든 Franka의 손끝 궤적을 UR5가 재현할 수 있는지 연구합니다. Franka의 손끝 위치·방향과 그리퍼 상태를 기록하고, UR5가 같은 손끝 움직임을 내는 관절각을 계산합니다. 실제 장비에서 카메라 관측을 쓸 수 있도록 그리퍼용 카메라 마운트도 설계하고 있습니다.

## 진행 상황

```mermaid
flowchart LR
    A["IMLE-VLA 정책<br/>LIBERO 실행"] --> B["Franka 손끝 궤적<br/>120개 샘플"]
    B --> C["UR5 목표 자세<br/>위치 이동량 20%"]
    C --> D["역기구학<br/>관절각 6개"]
    D -.-> E["실물 UR5 재현<br/>검증 중"]
```

| | 단계 | 결과 |
| :-: | --- | --- |
| ✅ | 정책 실행 | 공개 체크포인트 `imle_vla_libero_h10_overall`을 추가 학습 없이 사용 |
| ✅ | 그릇 옮기기 | LIBERO Spatial 10개 작업을 각 1회 실행해 모두 성공 |
| ✅ | 접시 밀기 | LIBERO Goal 05를 1회 실행해 성공 |
| ✅ | 궤적 추출 | 접시 밀기의 손끝 자세, 손가락 상태, 그리퍼 명령을 120스텝 기록 |
| ✅ | UR5 변환 | 목표 자세 120개와 각 자세의 여섯 관절각 계산 |
| 🔄 | 실물 재현 | 실행 시작 응답을 확인하지 못해 아직 검증 중 |

> [!NOTE]
> 작업마다 한 번씩만 실행한 결과이므로 성공률로 해석할 수 없습니다.

## 궤적 변환

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/trajectory-dark.svg">
  <img src="assets/trajectory-light.svg" alt="시작점을 맞춰 겹쳐 그린 Franka와 UR5의 손끝 경로. UR5 경로는 Franka와 모양이 같고 크기는 20%이다.">
</picture>

시뮬레이터에서 관측한 Franka의 손끝 자세를 다음과 같이 UR5 목표로 바꿨습니다.

| | Franka 원본 | UR5 목표 |
| --- | --- | --- |
| 위치 이동량 | 100% | **20%** (경로 길이 80.2 cm → 16.0 cm) |
| 방향 변화 | 100% | **100%** (축소하지 않음) |
| 샘플 간격 | 0.05초 | **0.2초** (4배 느리게) |
| 전체 시간 | 5.95초 | **23.8초** |

| 데이터 | 내용 |
| --- | --- |
| [`tcp.csv`](simulation/franka/trajectories/tcp.csv) | Franka 손끝 자세, 손가락 상태, 그리퍼 명령 |
| [`ur5_tcp_preview.csv`](simulation/ur5/trajectories/ur5_tcp_preview.csv) | UR5 목표 손끝 자세 |
| [`ur5_ik_checked.csv`](simulation/ur5/trajectories/ur5_ik_checked.csv) | UR5 목표 손끝 자세와 여섯 관절각 |

열 설명과 사용할 때 주의할 점은 [시뮬레이션 문서](simulation/README.md#접시-밀기-궤적)에 있습니다.

## 그릇 옮기기

서로 다른 위치에 놓인 검은 그릇을 집어 접시에 놓는 작업입니다.

| 접시와 라메킨 사이 | 서랍 안 | 과자 상자 옆 | 수납장 위 |
| :-: | :-: | :-: | :-: |
| <img src="assets/previews/libero-spatial-00.gif" width="200" alt="접시와 라메킨 사이의 그릇 옮기기"> | <img src="assets/previews/libero-spatial-04.gif" width="200" alt="서랍 안의 그릇 옮기기"> | <img src="assets/previews/libero-spatial-06.gif" width="200" alt="과자 상자 옆의 그릇 옮기기"> | <img src="assets/previews/libero-spatial-09.gif" width="200" alt="수납장 위의 그릇 옮기기"> |

[10개 작업 모두 보기 →](simulation/README.md#franka-시뮬레이션-영상)

## 카메라 마운트

UR5에 장착한 Robotiq 2F-85 그리퍼에 Arducam B044601 카메라를 다는 마운트입니다. 파일명을 누르면 GitHub의 3D 뷰어로 열립니다.

| 앞 클램프 | 하단 클램프 | 뒤쪽 프레임 |
| :-: | :-: | :-: |
| <img src="assets/mount-front-clamp-35mm.png" width="260" alt="앞 클램프 3D 모델"> | <img src="assets/mount-lower-clamp.png" width="260" alt="하단 클램프 3D 모델"> | <img src="assets/mount-rear-frame-35mm.png" width="260" alt="뒤쪽 프레임 3D 모델"> |
| [`front_clamp_35mm.stl`](hardware/camera-mount/stl/front_clamp_35mm.stl) | [`lower_clamp.stl`](hardware/camera-mount/stl/lower_clamp.stl) | [`rear_frame_35mm.stl`](hardware/camera-mount/stl/rear_frame_35mm.stl) |

부품 크기와 로봇·카메라·서버 사양은 [실험 장비 문서](hardware/README.md)에 있습니다.

## 레포지토리 구조

```text
.
├── simulation/
│   ├── franka/
│   │   ├── trajectories/    # 손끝 궤적 원본
│   │   └── videos/          # LIBERO 실행 영상 11개
│   └── ur5/trajectories/    # 변환한 목표 자세와 관절각
├── hardware/
│   └── camera-mount/stl/    # 3D 프린팅용 부품 3개
└── assets/                  # 문서용 미리보기와 그림
```

## 공개 예정 자료

- [ ] LIBERO 평가 결과
- [ ] Franka 손끝 궤적 기록 스크립트
- [ ] 카메라 마운트 조립 자료

## 사용한 프로젝트

- **IMLE-VLA** · [논문](https://arxiv.org/abs/2609.10915) · [코드](https://github.com/kianhk6/IMLE-VLA) · [체크포인트](https://huggingface.co/kinster/IMLE-VLA) · [프로젝트 페이지](https://kianhk6.github.io/IMLE-VLA/)
- **LIBERO** · [시뮬레이션 벤치마크](https://github.com/Lifelong-Robot-Learning/LIBERO)
