# IMLE-VLA 기반 Franka → UR5 궤적 전이 실험

공개 IMLE-VLA 정책이 시뮬레이션에서 만든 Franka의 손끝 궤적을 UR5가 재현할 수 있는지 연구하고 있습니다. Franka에서 물체 조작 작업을 실행해 손끝 위치·방향과 그리퍼 상태를 기록하고, UR5에서 같은 손끝 자세를 만드는 관절각을 계산합니다. 실제 장비에서 카메라 관측을 활용할 수 있도록 그리퍼에 장착할 카메라 마운트도 함께 설계하고 있습니다.

## 시뮬레이션과 궤적 변환

[시뮬레이션 파일 안내와 CSV 열 설명](simulation/README.md)

| 단계 | 현재 결과 |
| --- | --- |
| IMLE-VLA 정책 실행 | 공개 LIBERO 체크포인트 `imle_vla_libero_h10_overall`을 추가 학습 없이 실행 |
| Franka 그릇 옮기기 | LIBERO Spatial의 10개 작업을 각 1회 실행해 10회 성공 |
| Franka 접시 밀기 | LIBERO Goal에서 접시를 스토브 앞으로 미는 작업 1회 성공 |
| 손끝 궤적 추출 | 접시 밀기에서 손끝 위치·방향, 손가락 관절 상태, 그리퍼 명령을 120스텝 기록 |
| UR5 경로 생성 | 시작점 기준 위치 이동량을 원본의 20%로 줄이고, 역기구학(IK)으로 목표 자세 120개에 대한 UR5의 여섯 관절각을 저장 |
| 실물 UR5 재현 | 실행 시작 응답을 확인하지 못해 저장된 경로의 실물 재현은 아직 검증 중 |

궤적은 시뮬레이터에서 관측한 Franka의 손끝 자세를 사용합니다. UR5용 CSV에는 시점별 목표 위치·방향과 계산한 관절각이 들어 있습니다.

## 접시 밀기 궤적 CSV

세 파일은 [접시 밀기 영상](simulation/franka/videos/libero-goal-05-plate-push.mp4?raw=true)에 대응하는 120개 샘플을 담고 있습니다.

| 데이터 | 내용 |
| --- | --- |
| [Franka TCP 원본](simulation/franka/trajectories/tcp.csv) | 시뮬레이션 시각, 실제 손끝 위치·방향, 손가락 상태와 그리퍼 명령 |
| [UR5 변환 경로](simulation/ur5/trajectories/ur5_tcp_preview.csv) | Franka 원본의 위치 이동량을 20%로 줄인 UR5 목표 자세 |
| [UR5 역기구학 결과](simulation/ur5/trajectories/ur5_ik_checked.csv) | 각 UR5 목표 자세에 대응하는 여섯 관절의 목표각 |

## Franka 시뮬레이션 영상

| 작업 | 영상 |
| --- | --- |
| 접시를 스토브 앞으로 밀기 | [LIBERO Goal 05](simulation/franka/videos/libero-goal-05-plate-push.mp4?raw=true) |
| 접시와 라메킨 사이의 그릇 들어 옮기기 | [Spatial 00](simulation/franka/videos/libero-spatial-00.mp4?raw=true) |
| 라메킨 옆의 그릇 들어 옮기기 | [Spatial 01](simulation/franka/videos/libero-spatial-01.mp4?raw=true) |
| 테이블 중앙의 그릇 들어 옮기기 | [Spatial 02](simulation/franka/videos/libero-spatial-02.mp4?raw=true) |
| 과자 상자 위의 그릇 들어 옮기기 | [Spatial 03](simulation/franka/videos/libero-spatial-03.mp4?raw=true) |
| 나무 수납장 맨 위 서랍의 그릇 들어 옮기기 | [Spatial 04](simulation/franka/videos/libero-spatial-04.mp4?raw=true) |
| 라메킨 위의 그릇 들어 옮기기 | [Spatial 05](simulation/franka/videos/libero-spatial-05.mp4?raw=true) |
| 과자 상자 옆의 그릇 들어 옮기기 | [Spatial 06](simulation/franka/videos/libero-spatial-06.mp4?raw=true) |
| 스토브 위의 그릇 들어 옮기기 | [Spatial 07](simulation/franka/videos/libero-spatial-07.mp4?raw=true) |
| 접시 옆의 그릇 들어 옮기기 | [Spatial 08](simulation/franka/videos/libero-spatial-08.mp4?raw=true) |
| 나무 수납장 위의 그릇 들어 옮기기 | [Spatial 09](simulation/franka/videos/libero-spatial-09.mp4?raw=true) |

## 실험 장비와 3D 프린팅

[로봇팔·그리퍼·카메라 모델과 서버 사양](hardware/README.md)

UR5와 Robotiq 2F-85 그리퍼에 Arducam B044601 카메라를 장착하기 위한 마운트를 설계했습니다. [출력용 STL 폴더](hardware/camera-mount/stl/)에 세 부품이 있습니다.

| 부품 | 출력 파일 |
| --- | --- |
| 앞 클램프 | [front_clamp_35mm.stl](hardware/camera-mount/stl/front_clamp_35mm.stl) |
| 하단 클램프 | [lower_clamp.stl](hardware/camera-mount/stl/lower_clamp.stl) |
| 뒤쪽 프레임 | [rear_frame_35mm.stl](hardware/camera-mount/stl/rear_frame_35mm.stl) |

## 공개 예정 자료

- LIBERO 평가 결과
- Franka 손끝 궤적 기록 스크립트
- 카메라 마운트 조립 자료

## 사용한 프로젝트

- [IMLE-VLA 논문](https://arxiv.org/abs/2609.10915)
- [IMLE-VLA 공식 코드](https://github.com/kianhk6/IMLE-VLA)
- [IMLE-VLA 공식 체크포인트](https://huggingface.co/kinster/IMLE-VLA)
- [LIBERO 시뮬레이션 벤치마크](https://github.com/Lifelong-Robot-Learning/LIBERO)
