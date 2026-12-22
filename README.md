<div align="center">

# UR5 Push-T · IMLE-VLA

**시뮬레이션에서 블록을 밀던 로봇이 실물에서는 왜 멈췄을까?**

[연구 과정](STORY.md)　·　[실험 결과](simulation/RESULTS.md)　·　[실물 원인 분석](simulation/sim2real/README.md)　·　[학습 방법](simulation/HOW_TRAINING_WORKS.md)　·　[실험 장비](hardware/README.md)

</div>

외부 카메라와 손목 카메라를 보고 UR5가 빨간 T자 블록을 초록 목표에 맞춰 미는 과제입니다. 공개 IMLE-VLA 모델을 세 차례에 걸쳐 추가 학습했습니다. 연구의 전환점은 **실물 로봇이 블록 윗면을 누르다 세 번 모두 보호 정지한 순간**이었습니다. 이후 시뮬레이션의 실패 판정과 학습 데이터를 함께 바꿨습니다.

## 지금 풀고 있는 문제

**블록 옆까지는 가는데, 높이만 오르내리고 옆으로 밀지 못합니다.** 윗면을 누르다 멈추던 문제를 고치려고 3라운드를 학습한 뒤, 실물 시험에서 주로 나타난 실패입니다.

![실물 시험의 손끝 경로. 블록 옆에 도착한 뒤 수평으로는 거의 움직이지 않고 높이만 오르내린다](simulation/assets/sim2real_followup/observed_paths.png)

모델에 주는 상태와 난수는 그대로 두고 카메라 영상만 바꿔 봤습니다. 외부 카메라를 시뮬레이션 영상으로 바꾸자 수평 이동 계획이 크게 늘었습니다. **실물과 시뮬레이션의 영상 차이가 주요 원인 후보**입니다.

![카메라 영상만 바꿨을 때의 높이 변화와 수평 이동](simulation/assets/height_diagnosis/height_and_camera.png)

다음 단계는 두 가지 추가 학습입니다. 실물과 비슷한 영상 조건을 넣는 것과, 멈춰 버린 상태에서 접촉 → 수평 밀기 → 정지로 이어지는 교정 시연을 넣는 것입니다. [원인 분석을 순서대로 읽기 →](simulation/sim2real/README.md)

## 여기까지 온 길

```mermaid
flowchart LR
    A["<b>공개 모델</b><br/>그대로는 못 함"] --> B["<b>1라운드</b><br/>시뮬레이션 56/200"]
    B --> C["<b>실물 0/7</b><br/>블록을 지나침"]
    C --> D["<b>2라운드</b><br/>실물처럼 보이는 시뮬레이션"]
    D --> E["<b>실물 0/3</b><br/>윗면을 누르고 정지"]
    E --> F["<b>3라운드</b><br/>모델 자신의 실수로 교정"]
    F --> G["<b>실물 성공 없음</b><br/>높이만 반복"]
    G -.-> H["<b>다음</b><br/>영상 조건 + 밀기 교정"]
    classDef fail fill:#fbe9e2,stroke:#cf572d,color:#172b43
    classDef step fill:#e8f1fc,stroke:#257de0,color:#172b43
    classDef next fill:#e3f4f1,stroke:#007c72,color:#172b43
    class C,E,G fail
    class A,B,D,F step
    class H next
```

## 시뮬레이션에서의 성공과 실패

| 목표에 맞춰 정지 · 12.4초 | 윗면을 눌러 실패 · 35.8초 |
| :---: | :---: |
| [![D 20,000이 블록을 옆에서 밀어 목표에 맞추는 장면](simulation/assets/D_020000_1994_r1.gif)](simulation/videos/D_020000_1994_r1.mp4?raw=true) | [![같은 모델이 같은 배치에서 블록 윗면을 누르는 장면](simulation/assets/D_020000_1994_r3.gif)](simulation/videos/D_020000_1994_r3.mp4?raw=true) |
| r1 · 최종 오차 **5.48 mm / 4.16°** | r3 · 최종 오차 **100.95 mm / 147.86°** |

<sub>최종 모델 D 20,000 · MuJoCo 배치 1994 · 저장된 궤적을 재렌더링한 약 2배속 영상입니다. 왼쪽은 전체, 오른쪽은 마지막 12.4초입니다. 클릭하면 각 시도의 전체 MP4가 열립니다. 우측 상단은 손목 카메라입니다.</sub>

## 어디까지 됐나

| 평가 환경 | 모델 | 성공 | 해석 |
| --- | --- | ---: | --- |
| 시뮬레이션 · 후보 선택 | D 20,000 | **105/400** | 기준 모델 2개 포함 6개 중 최다 성공 |
| 시뮬레이션 · 최종 평가 | D 20,000 | **78/400** | 처음 보는 배치 50개에서 **19.5%** |
| 실물 UR5 · 1라운드 | 36,000 | **0/7** | 블록 위를 지나침 |
| 실물 UR5 · 2라운드 | 40,000 | **0/3** | 윗면을 누르다 보호 정지 |
| 실물 UR5 · 3라운드 | D 20,000 · F 3,750 · H 5,000 | 성공하지 못함 | 접근 후 위아래 반복, H는 조금씩 밀기 |

**3라운드 실물 시험에서는 블록까지 접근한 뒤 목표 방향으로 충분히 밀어오는 경로를 예측하지 못했습니다.** 아래는 시뮬레이션 최종 평가 400회의 종료 사유입니다. 같은 열은 블록과 목표의 초기 배치가 같고, 각 행에서는 모델이 계획을 샘플링할 때 쓰는 난수를 바꿨습니다.

![최종 평가 400회 중 목표 정지 76회, 윗면 누름 183회, 시간 종료 139회, 도달 범위 밖 2회](simulation/assets/final_outcomes.svg)

- **가장 흔한 실패는 윗면 누르기**였습니다. 실패 322회 중 183회(56.8%)를 차지했습니다. 50개 배치 중 14개에서는 여덟 번 모두 실패했습니다.
- **성공 집계와 정지 여부**를 구분했습니다. 최종 오차가 10 mm, 5° 이내이고 누르기로 종료되지 않은 78회 중 76회는 목표에서 정지했고, 2회는 제한 시간에 도달했습니다. 정지까지 요구하면 **19.0%**입니다.

[400회 평가 CSV](simulation/data/D_020000_final.csv) · [판정 방식과 반복별 결과](simulation/RESULTS.md#최종-시험-한-번만)

## 3라운드 실물 시험에서 발견한 문제

| 저장본 | 실물 영상 | 관찰 |
| --- | --- | --- |
| 2라운드 40,000 | [MP4](simulation/videos/Round2_40000.mp4?raw=true) | 블록 윗면을 누르다 정지 |
| D 20,000 | [MP4](simulation/videos/Round3_D20000.mp4?raw=true) | 접근 후 위아래 반복 |
| F 3,750 | [MP4](simulation/videos/Round3_F3750.mp4?raw=true) | 벌점을 끄고 추가 학습했어도 같은 반복 |
| H 5,000 | [MP4](simulation/videos/Round3_H5000.mp4?raw=true) | 반복하지만 조금씩 목표 방향으로 밀기 |

실행 길이를 바꾸고, 로봇을 정지시킨 채 50스텝의 전체 예측도 확인했습니다. 정체된 한 장면에서는 D 모델의 후보 8개 모두 50스텝을 예측해도 수평 최대 이동량이 5 mm 미만이었습니다. 현재는 **학습된 모델이 접근 이후의 밀기 경로를 충분히 예측하지 못하는 문제**로 판단합니다.

[실물 영상과 실패 분석 자세히 보기 →](simulation/sim2real/REAL_ROBOT_ROUND3.md)

12월 22일에는 저장된 실물 관측으로 상태·난수를 고정하고 카메라 입력을 교차 비교했습니다. 실물 영상에서 작았던 수평 이동 예측이 시뮬레이션 영상으로 바꾸면 증가했습니다. 낮은 옆면 접근 위치에서도 초기 상승은 나왔지만 시뮬레이션에서 계속 관측하며 실행하면 이후 밀기도 발생했습니다. 추가 진단 27회에서 목표 정지 성공은 없었고, 9회는 윗면 누름으로 중단됐습니다. [높이 반복과 영상 차이를 분리한 실험 →](simulation/sim2real/SIM2REAL_HEIGHT_ANALYSIS.md)

이후 전체 영상·여백 전처리를 390배치로 비교하고, 실패 관측의 초기 8후보를 각각 따라가는 최대 60초 시뮬레이션 분기 24개도 실행했습니다. 첫 관측 이후에는 시뮬레이션 영상을 사용하므로 **실물 성공률이나 모델 순위로 해석하지 않습니다.** 누름·정체 검사 코드와 수치 자료도 함께 공개합니다. [후속 실험과 예측 경로 →](simulation/sim2real/SIM2REAL_FOLLOWUP.md) · [두 RGB에서 최종 명령까지 →](simulation/sim2real/INFERENCE_PIPELINE.md)

## 실험 결과가 바꾼 세 가지 결정

| 관찰 | 다음 실험 | 확인한 결과 |
| --- | --- | --- |
| **① 예측 오차가 줄어도** 목표를 지나쳤다 | 같은 모델로 계획을 다시 세우는 방식 6개를 비교했다 | 고정 10스텝은 1/200, 계획 8개의 일치도에 따라 실행 길이를 바꾸면 **17/200** |
| **② 실물에서 보호 정지**가 발생했다 | 윗면을 5스텝 연속 누르면 실패로 처리했다 | 같은 2라운드 70,000 모델이 기존 평가 **59/200**, 새 평가 **36/200** |
| **③ 벌점만으로는** 개선이 뚜렷하지 않았다 | B 모델이 직접 실패한 장면에서 전문가가 이어서 미는 시연으로 D를 학습했다 | 선택용 배치에서 B **66/400**, D **105/400** |

![3라운드 선택용 평가에서 D 20,000은 105회, F 3,750은 99회 성공](simulation/assets/candidates.svg)

D와 F는 400회 중 6회 차이였습니다. 실물에서 관찰한 세 장면을 재현한 시뮬레이션에서는 F가 39/60으로 D의 36/60보다 높았습니다. 사전에 정한 선택 기준은 위 400회의 성공 수였습니다. [A~H의 차이와 중단한 실험 읽기 →](STORY.md#round3)

## 연구 자료

| 궁금한 점 | 자료 |
| --- | --- |
| 공개 모델은 왜 추가 학습이 필요했나? | [좌우 반전 실험](sim/README.md) · [실행 코드와 테스트](sim/push_t/) · [예측값 CSV](sim/push_t/results/offline_inference.csv) |
| 시연은 어떻게 만들고 검증했나? | [시연 영상](simulation/README.md#시연-영상) · [데이터 버전과 실패 기록](simulation/DEMO_HISTORY.md) |
| 모델의 어느 부분을 학습했나? | [LoRA와 동작 모델 학습](simulation/HOW_TRAINING_WORKS.md) · [체크포인트별 결과](simulation/RESULTS.md) |
| 실물 환경은 어떻게 구성했나? | [UR5와 카메라 마운트 STL](hardware/README.md) · [카메라 배치](hardware/camera-observations.md) · [실물 시험 영상](simulation/RESULTS.md#7-실물-ur5-시험) |
| 두 RGB 영상에서 최종 액션은 어떻게 나오나? | [입출력 차원·후보 선택·TCP 제어](simulation/sim2real/INFERENCE_PIPELINE.md) · [추가 진단과 공개 CSV](simulation/sim2real/SIM2REAL_FOLLOWUP.md) |

## 폴더 지도

```text
.
├── STORY.md                  연구 과정: 왜 했고, 무엇에 막혔고, 어떻게 바꿨나
├── simulation/               추가 학습과 평가
│   ├── RESULTS.md                모든 시험 결과표
│   ├── HOW_TRAINING_WORKS.md     시연 → 학습 → 평가 방법
│   ├── DEMO_HISTORY.md           시연 데이터 버전과 문제 기록
│   ├── sim2real/                 실물 실패의 원인 분석  ← 지금 하는 일
│   │   └── offline_safety/           누름·정체 검사 코드와 시험
│   ├── plots/                    모든 차트를 그리는 코드
│   ├── data/                     차트와 표의 원본 수치 (CSV)
│   └── assets/ · videos/         그림과 영상
├── sim/                      추가 학습 전, 공개 모델을 시험한 코드
└── hardware/                 UR5, 카메라 배치, 3D 프린팅 부품
```

이 저장소에는 초기 오프라인 추론 코드, 장비 설계, 실험 기록과 평가 자료가 있습니다. 추가 학습 코드 전체와 학습된 가중치는 포함하지 않습니다. [차트 다시 만들기](simulation/README.md#차트-다시-만들기)

**기반 프로젝트**　[IMLE-VLA 논문](https://arxiv.org/abs/2609.10915) · [코드](https://github.com/kianhk6/IMLE-VLA) · [공개 가중치](https://huggingface.co/kinster/IMLE-VLA) · [프로젝트 페이지](https://kianhk6.github.io/IMLE-VLA/) · [MuJoCo](https://github.com/google-deepmind/mujoco) · [LeRobot](https://github.com/huggingface/lerobot)
