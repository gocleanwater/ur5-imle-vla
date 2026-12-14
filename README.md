# IMLE-VLA를 활용한 실물 UR5 Push-T

손목 카메라와 삼각대에 고정한 외부 카메라를 사용해, 실물 UR5가 T자 블록을 목표 위치와 방향으로 밀도록 하는 프로젝트입니다. IMLE-VLA의 공개 가중치를 사용해 두 카메라 영상과 UR5의 손끝 상태로 다음 움직임을 예측하는 실험을 준비하고 있습니다.

[실험 장비](hardware/README.md) · [IMLE-VLA 논문](https://arxiv.org/abs/2609.10915)

## 카메라 마운트

UR5에 장착한 Robotiq 2F-85 그리퍼에 Arducam B044601 카메라를 다는 마운트입니다. 파일명을 누르면 GitHub의 3D 뷰어로 열립니다.

| 앞 클램프 | 하단 클램프 | 뒤쪽 프레임 |
| :-: | :-: | :-: |
| <img src="assets/mount-front-clamp-35mm.png" width="260" alt="앞 클램프 3D 모델"> | <img src="assets/mount-lower-clamp.png" width="260" alt="하단 클램프 3D 모델"> | <img src="assets/mount-rear-frame-35mm.png" width="260" alt="뒤쪽 프레임 3D 모델"> |
| [`front_clamp_35mm.stl`](hardware/camera-mount/stl/front_clamp_35mm.stl) | [`lower_clamp.stl`](hardware/camera-mount/stl/lower_clamp.stl) | [`rear_frame_35mm.stl`](hardware/camera-mount/stl/rear_frame_35mm.stl) |

부품 크기와 로봇·카메라·서버 사양은 [실험 장비 문서](hardware/README.md)에 있습니다.

## 사용한 프로젝트

- **IMLE-VLA** · [논문](https://arxiv.org/abs/2609.10915) · [코드](https://github.com/kianhk6/IMLE-VLA) · [체크포인트](https://huggingface.co/kinster/IMLE-VLA) · [프로젝트 페이지](https://kianhk6.github.io/IMLE-VLA/)
