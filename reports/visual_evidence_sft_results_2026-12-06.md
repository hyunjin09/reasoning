# Qwen3-VL-2B-Thinking 시각 근거 SFT 실험 결과

2026년 12월 6일 · RTX A6000 8장 · MathVision test 3,040문항

다른 서버에서는 Git에 포함된 집계 자료와 보관본의 복원 절차를 함께 확인한다. [서버 인계와 검증 방법](../outputs/visual_evidence_sft_20261206/README.md)

검증된 시각 전제와 그 전제를 그림에서 확인하는 근거를 학습시키면, 작은 Thinking 모델의 시각 수학 정답률이 올라가는지 조사했다. 같은 3,348문항으로 학습한 세 어댑터는 모두 원래 프롬프트에서 미학습 2B의 **46.38%**보다 낮은 **12.07~13.45%**를 기록했다. 주관식·객관식 프롬프트를 분리하자 주관식에 보기 글자를 쓰는 현상은 거의 사라졌고, 가장 높은 점수는 **전제+근거 모델의 544/3,040, 17.89%**였다. 학습 후 공통으로 나타난 가장 큰 변화는 모델이 풀이를 일찍 끝낸다는 점이다. [기존 프롬프트 결과](../runs/visual_evidence_sft_20261205_a6000_r1_eval_r3/evaluation/mathvision/results.json) · [유형별 프롬프트 결과](../runs/visual_evidence_mathvision_typed_20261206_r1/evaluation/mathvision/results.json)

## 무엇을 학습했나

세 조건은 공식 `Qwen/Qwen3-VL-2B-Thinking` revision `33e0ad94c327808ebc7d3bbc97e78e600f1eeecd`에서 각각 시작했다. 학생은 원본 이미지, 질문, 해당하는 경우 선택지를 받았다. 같은 문항에 같은 수학 풀이와 정답을 쓰고, 풀이 앞에 붙이는 시각 정보만 달리했다. 아래 토큰 수는 최종 답안을 제외한 학습용 추론 본문의 중앙값이다. [실험 설계](../plan/visual_evidence_sft_20261205.md) · [타깃 구성 코드](../scripts/visual_evidence_sft/records.py)

| 학습 조건 | 학생이 생성하도록 감독한 내용 | 추론 본문 | 학습 직후 개발 8문항 정답 |
|---|---|---:|---:|
| 일반 SFT | 수학 풀이 → 정답 | 57토큰 | 5/8 |
| 전제 ② | 그림에서 읽은 수학적 사실 → 같은 풀이 → 정답 | 101토큰 | 4/8 |
| 전제+근거 ②+③ | 같은 전제 → 그림에서 이를 확인하는 표시·위치 → 같은 풀이 → 정답 | 123토큰 | 6/8 |

예를 들어 ②는 “변 AB와 BC에 같은 눈금이 있다”이고, ③은 “두 변의 내부를 같은 모양의 사선 하나가 가로지른다”이다. 학습 데이터는 구조화된 선택지가 있는 Geometry3K 1,391문항과 `choices` 필드가 비어 있는 We-Math 2.0 MathBook 1,957문항이었다. MathBook에는 정답이 A–D 한 글자인 문항이 628개 있고, 그중 479개에는 질문 본문에 A–D 선택지 표지가 있다. 데이터 출처에 따라 선택지의 저장 방식이 달랐고, 실제 답안 유형은 MathBook 안에서도 섞여 있다. 개발 문항은 이미지 계열별로 분리했다. [라벨 정의와 데이터 구성](research_handoff_2026-12-05.md) · [학습 자료의 답안 형식 재검사](visual_evidence_distillation_handoff_2026-12-06.md#보류된-sft의-확인-결과)

단일 시드 42, BF16, 언어 디코더 LoRA(rank 16, alpha 32), 최대 학습률 `1e-4`, 유효 배치 32로 학습했다. 세 조건 모두 1 epoch, 105회 업데이트를 완료했고 최종 어댑터를 평가했다. 개발 8문항 점검에서는 세 모델 모두 8개 답안을 끝까지 출력했다. 이 작은 점검은 생성과 저장·재로딩이 동작한다는 것을 확인했지만, 이후 전체 평가에서 드러난 성능 저하를 포착하기에는 부족했다. [학습 설정](../runs/visual_evidence_sft_20261205_a6000_r1/code/visual_evidence_sft/train.py) · [완료·모니터링 기록](../runs/visual_evidence_sft_20261205_a6000_r1/monitoring/summary.json)

## MathVision 전체 평가

모든 점수의 분모는 전체 3,040문항, 주관식 1,508문항, 객관식 1,532문항이다. 같은 이미지와 문항 순서, 고정된 LMMS-Eval MathVision 채점기를 사용했다. 조건별 문항당 한 번 생성했고 temperature 1.0, top-p 0.95, top-k 20, seed 42, 최대 신규 토큰 40,960을 적용했다. [평가 설정과 채점기 revision](../runs/visual_evidence_mathvision_typed_20261206_r1/plan.json)

| 프롬프트 | 모델 | 전체 정답 수 | 전체 정답률 | 주관식 정답률 | 객관식 정답률 |
|---|---|---:|---:|---:|---:|
| 기존 | 미학습 2B | 1,410 | **46.38%** | 40.58% | 52.09% |
| 기존 | 일반 SFT | 367 | 12.07% | 0.73% | 23.24% |
| 기존 | 전제 ② | 409 | 13.45% | 0.93% | 25.78% |
| 기존 | 전제+근거 ②+③ | 404 | 13.29% | 1.39% | 25.00% |
| 유형별 | 일반 SFT | 493 | 16.22% | 8.69% | 23.63% |
| 유형별 | 전제 ② | 516 | 16.97% | 8.22% | 25.59% |
| 유형별 | 전제+근거 ②+③ | 544 | **17.89%** | **9.28%** | **26.37%** |

기존 프롬프트에서 미학습 2B가 맞히고 각 어댑터가 틀린 문항은 일반·②·②+③ 순으로 **1,194 / 1,171 / 1,154개**였다. 반대로 새로 맞힌 문항은 **151 / 170 / 148개**였다. ②와 일반 SFT의 전체 정확도 차이는 +1.38%p(이미지 계열 단위 paired bootstrap 95% 구간 −0.03~+2.89%p)였다. ②+③이 유형별 평가에서 가장 높았으나, 학습 시드 1회이며 유형별 프롬프트의 미학습 2B 점수는 미측정이다. 프롬프트 수정 후 수치는 각 어댑터 자체의 전후 비교에 사용한다. [동일 프롬프트 문항별 비교](../runs/visual_evidence_sft_20261205_a6000_r1_eval_r3/evaluation/mathvision/results.json) · [유형별 응답 9,120건 검증](../runs/visual_evidence_mathvision_typed_20261206_r1/complete.json)

## 프롬프트를 고쳐 해결된 문제

기존 프롬프트는 주관식에도 “For a multiple-choice problem, put only the option letter inside the box.”라는 문장을 붙였다. 별도 개발 표본에서 ② 모델로 세 프롬프트를 비교한 결과는 다음과 같다. 주관식은 MathBook 수치형 32개, 객관식은 Geometry3K 32개였다. [개발셋 프롬프트 비교](../runs/visual_evidence_prompt_ablation_20261206_r1/results.json)

| 개발 프롬프트 | 수치형 주관식 정답 | 주관식 A~E 단독 출력 | 객관식 정답 |
|---|---:|---:|---:|
| 기존 문장 유지 | 4/32 | 27/32 | 14/32 |
| 문장 삭제 | 17/32 | 0/32 | 12/32 |
| 해당 답안 유형 명시 | 13/32 | 0/32 | 16/32 |

이 결과로 주관식에서는 해당 문장을 삭제하고, 객관식에서는 선택한 보기의 글자만 상자에 쓰라고 명시했다. 공식 선택지 유무로 유형을 판별했다. 아래 비율은 전체 주관식을 분모로 쓴 **최종 답에 A~E 한 글자만 박스로 출력한 비율**이다. 마지막 열은 실제로 수치 답을 요구한 주관식에서 같은 현상을 센 결과다. [프롬프트 적용 규칙](../runs/visual_evidence_mathvision_typed_20261206_r1/plan.json) · [유형별 집계](../runs/visual_evidence_mathvision_typed_20261206_r1/evaluation/mathvision/results.json)

| 모델 | 전체 주관식 기존 → 유형별 (1,508개) | 비율 변화 | 수치형 기존 → 유형별 (1,413개) |
|---|---:|---:|---:|
| 일반 SFT | 1,297 → 1 | 86.01% → 0.07% | 1,226 → 0 |
| 전제 ② | 1,346 → 3 | 89.26% → 0.20% | 1,263 → 2 |
| 전제+근거 ②+③ | 1,256 → 2 | 83.29% → 0.13% | 1,186 → 1 |

미학습 2B는 기존 프롬프트에서도 수치형 주관식에 A~E만 답한 사례가 0건이었다. 프롬프트 수정 후 세 어댑터의 주관식 정확도는 7.29~7.96%p 올랐고, 객관식 변화는 −0.20~+1.37%p였다. 규칙 선택에는 개발 문항을 사용했다. 문제를 발견한 MathVision test에 다시 적용한 결과이므로, 새 벤치마크에서의 일반화는 별도로 확인해야 한다. [기존 응답 감사](../runs/visual_evidence_sft_20261205_a6000_r1_eval_r3/evaluation/mathvision/response-audit.json)

## 프롬프트를 고친 뒤에도 남은 문제

- **답을 정상적으로 마무리해도 틀렸다.** 유형별 평가 오답 7,567건 중 7,557건은 최종 답 하나를 온전한 박스에 넣었다. 생성 한도에 도달한 응답은 9,120건 중 0건이었다. MathVision 1번에서 ②+③ 모델은 기차 번호를 `90, 80, 70, ?, 50`으로 읽고 10씩 감소하는 규칙까지 찾았지만, 물음표 위치를 지나쳐 `40`을 답했다. 정답은 `60`이다. [문항 1번 원문](../runs/visual_evidence_mathvision_typed_20261206_r1/evaluation/mathvision/predictions/support/1.json) · [오답 형식 감사](../runs/visual_evidence_sft_regression_audit_20261206_r1/audit.json)
- **학습 후 생성이 급격히 짧아졌다.** 같은 기존 프롬프트에서 응답 전체 평균은 미학습 2B **15,215토큰**, 일반 **84**, ② **149**, ②+③ **164토큰**이었다. 유형별 프롬프트에서도 세 어댑터의 응답 중앙값은 **79 / 128.5 / 145토큰**이었다. 별도 Transformers/PEFT 경로의 개발 출력에서도 짧은 생성이 관찰됐다. 생성 길이와 정확도가 함께 줄었다는 관찰만으로, 길이를 늘렸을 때의 정확도 회복 폭을 예측할 수는 없다. [생성 길이·개발 출력 진단](../runs/visual_evidence_sft_regression_audit_20261206_r1/audit.json)
- **교사와 학생이 풀어야 했던 과제가 달랐다.** GPT에는 질문·보기와 이미 검증된 전제를 텍스트로 주고, 식이나 추론에서 시작하는 180단어 미만의 한 문단을 요청했다. 반면 학생은 이미지에서 필요한 전제와 대상을 직접 찾아야 했다. 일반 조건도 이렇게 만든 수학 풀이를 사용했다. 검증된 전제는 활용할 가치가 있지만, 이 타깃이 그림 판독부터 답 검산까지의 자유 풀이를 얼마나 가르쳤는지는 열려 있다. [교사 입력과 생성 지시](../scripts/visual_evidence_sft/prepare.py) · [학생 입력과 타깃](../scripts/visual_evidence_sft/records.py)

기존 4B-Thinking 자유 풀이 감사와 학습셋을 ID로 연결하면 3,348개 모두 대응한다. 4B 최종 답은 **정답 2,936개, 오답 404개, 채점 불가 8개**였다. 4B 정답 문항만 짝지어 보면 GPT 일반 풀이 본문 중앙값은 **152자**, 4B 추론 본문은 **약 5,896자**였다. 여기서 단위는 양쪽 모두 문자다. 정답률과 풀이 길이는 대조할 수 있지만, 정답을 맞힌 4B 풀이의 중간 시각 판단까지 전부 검증됐다는 뜻으로 해석할 수는 없다. [4B 문항별 감사](../runs/visual_evidence_preference_20261205_reaudit_v5/diagnostics/item_audit.jsonl) · [대응하는 SFT 본문](../runs/visual_evidence_sft_20261205_a6000_r1/answers/reviewed.jsonl)

## 원인 해석과 후속 실험 제안

아래에 제안한 원문 대 압축 풀이 비교는 CPU 사전 검증까지 진행한 뒤 보류했다. [현재 증류 방향과 인수인계](visual_evidence_distillation_handoff_2026-12-06.md)

우선 검증할 가설은 **세 조건에 공통인 짧은 교사 풀이와 이른 추론 종료 감독이 기존 2B의 자유 풀이 행동을 바꿨다**는 것이다. 고정된 교사 답변으로 학습하는 off-policy SFT에서는 학생이 잘못된 대상을 고른 뒤 스스로 생성하는 문맥을 학습 중에 접할 기회가 적다. 현재 비교에서는 교사의 입력, 풀이 압축, 학습률, 데이터 출처·유형이 함께 작용할 수 있다. 큰 Qwen이 생성한 풀이도 저장해 두고 SFT하면 off-policy다. 어느 요인이 주원인인지, on-policy 단계가 필요한지는 아직 검증할 질문이다.

선행연구에도 SFT 직후 성능 저하가 있었다. OpenVLThinker는 필터링 전 SFT 후 MathVista가 **68.5%에서 48.4%**로 하락했고, 검증된 응답 재생성과 RL을 거친 최종 모델은 MathVision 전체에서 **24.0%에서 25.3%**로 개선됐다. Qwen3-VL 공식 보고서는 경량 모델에 교사 응답 증류 후 학생 생성 경로에서 교사·학생 분포를 맞추는 단계를 기술한다. 한편 Hide to See에서는 같은 2B-Thinking을 8B 교사 응답 위에서 reverse-KL로 증류한 기본 조건도 7개 벤치마크 평균이 **24.12에서 38.26**으로 올랐다. 이 평균에는 MathVision이 없고 생성 한도는 4,096토큰이다. 세 결과를 종합하면, 교사 크기나 추론 길이 하나만으로 우리 성능 저하를 설명하기 어렵다. [OpenVLThinker](https://arxiv.org/html/2503.17352v1#S4) · [Qwen3-VL 기술보고서](https://arxiv.org/html/2511.21631v2#S4.SS3) · [Hide to See](https://arxiv.org/html/2605.11651v1#S3)

**후속 제안은 같은 교사·같은 문항에서의 압축 풀이 대 원문 풀이 비교다.** 기존 시각 라벨을 유지하고, 이전 서버에서 4B 정답 풀이 원문을 회수해 해시와 시각 근거를 확인한다. 동일한 검증 풀이의 한 문단 압축본과 이미지 판독·계산·검산이 담긴 원문을 각각 같은 미학습 2B에 학습한다. 문항, 데이터 순서, LoRA, 학습률, 업데이트 수를 맞추고 감독 토큰 수와 이미지 포함 8,192토큰 학습 한도에 걸리는 비율을 기록한다. 두 조건이 모두 쓸 수 있는 문항과 제외 문항의 특성도 남긴다.

판정 기준은 같은 프롬프트와 생성 예산에서의 **개발셋 전체·주관식·객관식 정답률, 베이스 정답을 잃거나 회복한 문항 수, 별도 시각 수학 검증셋으로의 전이**다. 이 비교로 풀이 압축의 영향부터 확인하고, 두 조건이 모두 퇴행하면 업데이트 강도를 별도로 점검한다. 4B 재라벨링과 이 후속 학습은 제안 단계다.

## 실행 기록과 재검산

| 기록 | Run ID |
|---|---|
| 세 어댑터 학습 | [visual_evidence_sft_20261205_a6000_r1](../runs/visual_evidence_sft_20261205_a6000_r1/launch.json) |
| 기존 프롬프트 전체 평가 | [visual_evidence_sft_20261205_a6000_r1_eval_r3](../runs/visual_evidence_sft_20261205_a6000_r1_eval_r3/evaluation/mathvision/results.json) |
| 개발 64문항 프롬프트 비교 | [visual_evidence_prompt_ablation_20261206_r1](../runs/visual_evidence_prompt_ablation_20261206_r1/results.json) |
| 유형별 프롬프트 전체 평가 | [visual_evidence_mathvision_typed_20261206_r1](../runs/visual_evidence_mathvision_typed_20261206_r1/evaluation/mathvision/results.json) |
| 응답·학습 타깃 사후 감사 | [visual_evidence_sft_regression_audit_20261206_r1](../runs/visual_evidence_sft_regression_audit_20261206_r1/audit.py) |

평가 준비 중 vLLM 0.11.0의 Qwen3-VL 모듈 이름 처리와 동시 실행 포트 충돌을 수정했다. 기존 프롬프트 점수는 이 수정을 적용해 완료한 r3의 값이다. 유형별 재평가에서는 비교 조건을 유지하기 위해 객관식 2261번의 기존 보기 기호 표기를 보존했고, 해당 한 문항을 제외한 민감도 결과도 저장했다. [실행 상태 기록](../workspace/workflow_state.md) · [유형별 평가 계획](../runs/visual_evidence_mathvision_typed_20261206_r1/plan.json)

저장된 응답을 재채점하거나 사후 감사를 재현하려면 저장소 루트에서 실행한다. 위의 상대 링크는 연구 클론 기준이며 대용량 결과는 `/mnt/aix23603/reasoning/outputs`에 있다.

```bash
bash runs/visual_evidence_mathvision_typed_20261206_r1/run.sh grade
.venv/bin/python -B runs/visual_evidence_sft_regression_audit_20261206_r1/audit.py
```
