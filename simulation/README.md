# MuJoCo에서 UR5 Push-T 학습하기

[처음으로](../README.md)　/　[연구 과정](../STORY.md)　/　[학습 방법](HOW_TRAINING_WORKS.md)　/　[결과표](RESULTS.md)　/　[실물 원인 분석](sim2real/README.md)

## 데이터와 평가의 흐름

| 단계 | 무엇을 바꿨나 | 기록 |
| --- | --- | --- |
| 시연 수집 | 두 카메라 시점과 마찰·조명을 바꾸고 자동 전문가의 시연을 검증했다. | [버전별 수량과 폐기 이유](DEMO_HISTORY.md) |
| 1단계 | v3 시연 1,900개로 12,000스텝 학습한 뒤 실행 방법 6가지를 비교했다. | [계획을 다시 세우는 주기](RESULTS.md#1-실행-방법-비교) |
| 1라운드 | 여러 버전의 시연을 섞어 40,000스텝 학습했다. 중간 체크포인트 10개를 직접 시험했다. | [예측 오차와 성공률](RESULTS.md#3-단계별-학습) |
| 2라운드 | 실물 카메라·그리퍼 방향을 반영하고 실물 시연을 더해 77,000스텝까지 학습했다. | [데이터 구성과 평가](RESULTS.md#6-2라운드-전체-학습) |
| 3라운드 | 윗면을 누르기 직전의 상태에서 전문가가 복구하는 시연을 수집했다. | [A–H 실험](../STORY.md#round3) · [최종 평가](RESULTS.md#최종-시험-한-번만) |
| 실물 시험 이후 | 높이만 반복하고 밀지 못하는 원인을 영상·상태·후보로 나눠 진단했다. | [실물 원인 분석](sim2real/README.md) |
| R7D | 배경을 섞은 영상으로 D를 5,000스텝 더 학습하고 실물에서 D와 비교했다. | [만든 과정](sim2real/R7D_TRAINING.md) · [12월 23일 실물 시험](sim2real/REAL_ROBOT_1223.md) · [수평 반복 분석](sim2real/HORIZONTAL_LOOP_1223.md) |

## 1라운드 저장본 고르기

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/round1_checkpoints-dark.svg">
  <img src="assets/round1_checkpoints-light.svg" alt="1라운드 저장본별 확신 정도 방식 성공 수. 20,000걸음부터 1단계 모델보다 높아지고, 24,000과 36,000이 가장 높다.">
</picture>

학습에 쓰지 않은 배치 1900-1949번에서, 모든 저장본을 먼저 50번씩 시험하고 상위 4개를 같은 배치에서 3번 더 돌렸습니다.

| 저장본 | 반복별 성공 (50번씩) | 성공 (200번) | 겹침 |
| --- | --- | --- | --- |
| **36,000 (선택)** | 9 · 18 · 14 · 15 | **56 (28%)** | **0.395** |
| 24,000 | 11 · 15 · 16 · 13 | 55 (27.5%) | 0.377 |
| 40,000 (마지막) | 9 · 10 · 13 · 13 | 45 (22.5%) | 0.358 |
| 20,000 | 10 · 10 · 8 · 11 | 39 (19.5%) | 0.298 |
| 1단계 모델 (기준) | 3 · 5 · 5 · 4 | 17 (8.5%) | 0.269 |

36,000과 24,000은 사실상 동점이며, 성공과 겹침이 둘 다 조금 높은 36,000을 2라운드 출발점으로 골랐습니다. 저장본별 전체 표와 실행 방법 비교, 비교용 작은 모델(Diffusion Policy) 결과는 [결과 문서](RESULTS.md)에 있습니다.

## 시연 영상

아래 네 영상은 자동 전문가가 생성한 학습 데이터입니다. B·D·E는 시연 유형으로, 3라운드의 모델 이름과 구분합니다. 클릭하면 전체 MP4가 열립니다.

| 기본 시연 (v3) | 천천히 마무리 (B) |
| :-: | :-: |
| <a href="videos/push_t_demos_grid.mp4?raw=true"><img src="assets/push_t_demos_grid.gif" width="360" alt="기본 시연"></a> | <a href="videos/push_t_slow_demos_grid.mp4?raw=true"><img src="assets/push_t_slow_demos_grid.gif" width="360" alt="천천히 마무리 시연"></a> |
| 배경, 조명, 카메라, 마찰, 무게를 시연마다 무작위로 | 목표 3 cm 안에서는 1.5 cm/s로 천천히 |
| **멈추기 (D)** | **회전 연습 (E)** |
| <a href="videos/push_t_stop_demos_grid.mp4?raw=true"><img src="assets/push_t_stop_demos_grid.gif" width="360" alt="멈추기 시연"></a> | <a href="videos/push_t_rotate_demos_grid.mp4?raw=true"><img src="assets/push_t_rotate_demos_grid.gif" width="360" alt="회전 연습 시연"></a> |
| 이미 맞춰진 블록은 건드리지 않고 기다리기 | 위치는 맞고 각도만 틀어진 블록 돌리기 |

## 학습한 모델의 동작

**1단계 모델의 실패** · 블록을 목표 가까이 가져가지만 각도를 맞추지 못하거나 다시 밀어 버립니다.

<a href="videos/push_t_failures_stage1.mp4?raw=true"><img src="assets/push_t_failures_stage1.gif" width="300" alt="1단계 모델의 실패 장면"></a>

**실물 UR5에서 1라운드 36,000 (5배속)** · T자 블록을 지나쳐 로봇 기준 계속 왼쪽으로 가기만 합니다.

<a href="videos/real_036000_failure_5x.mp4?raw=true"><img src="assets/real_036000_failure_5x.gif" width="300" alt="실물 UR5가 36,000 모델로 T자 블록을 지나쳐 왼쪽으로 계속 가는 모습, 5배속"></a>

**3라운드 D 20,000** · 같은 초기 배치에서 [목표에 정지한 시도](videos/D_020000_1994_r1.mp4?raw=true)와 [윗면을 누른 시도](videos/D_020000_1994_r3.mp4?raw=true)를 [첫 화면](../README.md#8-최종-평가)에서 비교할 수 있습니다.

## 차트 다시 만들기

저장소 루트에서 Python 3.10 이상으로 실행합니다. 모두 저장소에 있는 CSV만 읽습니다.

```bash
python simulation/plots/plot_results.py             # 최종 평가 400회 (추가 패키지 없음)
python simulation/plots/plot_height_diagnosis.py    # 높이 반복 진단 5장 (numpy, matplotlib)
python simulation/plots/plot_sim2real_followup.py   # 실물 경로와 후속 실험 4장 (numpy, matplotlib)
python simulation/plots/plot_real_1223.py           # 12월 23일 실물 경로 1장 (numpy, matplotlib)
python simulation/plots/plot_loop_1223.py           # 수평 반복 분석 2장 (numpy, matplotlib)
```

색과 글꼴은 [viz_style.py](plots/viz_style.py)에서 한꺼번에 바꿉니다. 한글 글꼴(Noto Sans CJK, 맑은 고딕, Apple SD 고딕 Neo 중 하나)이 필요합니다.

[최종 평가 CSV](data/D_020000_final.csv)의 각 행은 반복 번호, 배치 번호, 성공 판정(1 또는 0), 종료 사유, 소요 시간(초), 최종 거리(mm)와 각도 오차(°)입니다. 1라운드 그래프는 별도로 만든 그림입니다.
