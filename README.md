# IMLE-VLA를 활용한 실물 UR5 Push-T

손목 카메라와 삼각대에 고정한 외부 카메라를 사용해, 실물 UR5가 T자 블록을 목표 위치와 방향으로 밀도록 하는 프로젝트입니다. IMLE-VLA의 공개 가중치가 두 카메라 영상과 UR5의 손끝 상태로 다음 움직임을 어떻게 예측하는지 시뮬레이션 장면으로 먼저 확인했고, Push-T 시연으로 추가 학습하는 것이 다음 단계입니다.

[시뮬레이션과 추론 결과](sim/README.md) · [실험 장비](hardware/README.md) · [IMLE-VLA 논문](https://arxiv.org/abs/2609.10915)

## 공개 모델로 추론해 본 결과

**공개된 IMLE-VLA LIBERO 모델은 추가 학습 없이는 UR5 Push-T에 쓸 수 없다고 판단했습니다.** 30 mm만 밀면 되는 순간에 253 mm를 움직이려 했고, 장면의 좌우를 뒤집어 정답이 반대가 되어도 똑같이 왼쪽으로 가겠다고 답했습니다. 이 모델의 학습 작업에는 Push-T와 UR5가 없습니다. 저장한 장면에 대한 예측만 본 결과이며, 모델로 로봇을 직접 움직인 시험은 아닙니다.

<img src="assets/push-t-inference-recorded.png" width="820" alt="원래 장면과 좌우를 뒤집은 장면에서 정답 방향과 모델의 답">

초록은 정답 방향, 빨강은 모델의 답입니다. 방법과 한계, 실행 방법은 [시뮬레이션과 추론 결과](sim/README.md)에 있습니다.

## 카메라 마운트

UR5에 장착한 Robotiq 2F-85 그리퍼에 Arducam B044601 카메라를 다는 마운트입니다. 파일명을 누르면 GitHub의 3D 뷰어로 열립니다.

| 앞 클램프 (20°) | 하단 클램프 | 뒤쪽 프레임 |
| :-: | :-: | :-: |
| <img src="assets/mount-front-clamp-35mm.png" width="260" alt="20° 기울인 앞 클램프 3D 모델"> | <img src="assets/mount-lower-clamp.png" width="260" alt="하단 클램프 3D 모델"> | <img src="assets/mount-rear-frame-35mm.png" width="260" alt="뒤쪽 프레임 3D 모델"> |
| [`front_clamp_35mm_tilt20_inward_flat.stl`](hardware/camera-mount/stl/front_clamp_35mm_tilt20_inward_flat.stl) | [`lower_clamp.stl`](hardware/camera-mount/stl/lower_clamp.stl) | [`rear_frame_35mm.stl`](hardware/camera-mount/stl/rear_frame_35mm.stl) |

부품 크기와 로봇·카메라·서버 사양은 [실험 장비 문서](hardware/README.md)에 있습니다.

## 사용한 프로젝트

- **IMLE-VLA** · [논문](https://arxiv.org/abs/2609.10915) · [코드](https://github.com/kianhk6/IMLE-VLA) · [체크포인트](https://huggingface.co/kinster/IMLE-VLA) · [프로젝트 페이지](https://kianhk6.github.io/IMLE-VLA/)
