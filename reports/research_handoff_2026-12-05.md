# Reasoning VLM의 시각 근거 확보 연구와 서버 간 인수인계

2026-12-05 스냅샷. 재개할 때 [AGENTS.md](../AGENTS.md), 이 문서, [현재 작업 상태](../workspace/workflow_state.md), [SFT 프로토콜](../plan/visual_evidence_sft_20261205.md) 순서로 읽는다. 주변 연구의 전체 목록이 필요하면 [이전 인수인계](research_session_handoff_2026-11-27.md)와 [실험 기록 요약](research_history_key_findings_2026-11-19.md)을 참고한다.

## 연구 목표와 현재 상태

**작은 Thinking VLM이 수학 문제에 필요한 시각적 사실을 스스로 골라 정확한 수학적 전제로 만들고, 그 전제를 써서 최종 정답률을 높일 수 있는가?** 평가의 중심은 MathVision 전체 3,040문항과 다른 시각 수학 벤치마크로의 전이다. 4B의 과거 전체 점수는 1,887/3,040(62.07%)이며 과거 프로젝트 목표는 +7%p 이상이었다. 이번 학습 모델은 **Qwen3-VL-2B-Thinking**이다. 현재 비교에는 동일한 평가 레시피의 미학습 2B와 세 2B 어댑터를 사용한다.

현재 서버의 Slurm **15134 일반 풀이**, **15135 ②**, **15136 ②+③**은 2026-12-05 확인 시 `PENDING (AssocGrpGRES)`였다. 각각 8 H100, 최대 72시간, 3시간 backfill 하한을 요청한다. 새 서버에서도 같은 세 SFT를 별도 실행으로 진행한다. 이식 모드는 완료된 4B 진단의 파일 증빙을 검사하고 새 클러스터에서 발급된 잡 ID를 사용한다. 원본 서버의 학습 큐와 산출물은 별도로 유지한다. 두 서버가 같은 seed로 실행하면 재현성 확인이다. 독립 seed 반복으로 집계하려면 별도 설계와 기록이 필요하다.

| 작업 | 상태 |
| --- | --- |
| Geometry3K train 및 We-Math 2.0 MathBook-Standard ②/③ | 영어 라벨 검수와 학습용 export 완료 |
| ① 선호쌍, 4B 오류 진단, 진단 기반 보강 | export 5,797쌍 및 2B/4B 로더 점검 완료 |
| 일반 풀이, ②, ②+③ SFT | 공통 3,348개 답안과 CPU 검증 완료. 세 원본 학습 잡 대기 |
| ① 선호 학습 | 데이터 준비 완료. trainer, 설정, 학습 및 평가 미실행 |
| 2B 성능 | 세 SFT 및 ①의 실제 학습 후 결과를 기다리는 단계 |

## 모델과 데이터 버전

| 용도 | 정확한 버전과 경로 |
| --- | --- |
| 일반 풀이, ②, ②+③ 학습 및 미학습 baseline | BF16 공식 **Qwen/Qwen3-VL-2B-Thinking**, `33e0ad94c327808ebc7d3bbc97e78e600f1eeecd`. 로컬 `/data/research/models/Qwen3-VL-2B-Thinking`. 정식 tokenizer, chat template, image processor와 함께 쓴다. [공식 체크포인트](https://huggingface.co/Qwen/Qwen3-VL-2B-Thinking/tree/33e0ad94c327808ebc7d3bbc97e78e600f1eeecd) · [파일별 SHA256](../infra/visual-evidence-sft-checkpoint.sha256) |
| 기존 4B 진단과 4B MathVision 기록 | Qwen/Qwen3-VL-4B-Thinking `1de27d8c51f12e819435303b9e84c4e25ba8401e`. 세 SFT를 복원할 때는 진단 결과 파일을 사용한다. |
| 라벨과 수학 풀이 생성·검수 | Codex CLI의 `gpt-6.2-sol`, medium. 새 서버에서 세 SFT를 반복할 때는 frozen export를 사용한다. |
| 세 SFT에서 읽는 자료 | `runs/visual_evidence_sft_20261205/answers/reviewed.jsonl` 3,348개와 해당 `student_image`. 같은 행의 `math`, `visual_premise`, `visual_support`를 조건별로 렌더한다. |
| SFT 개발 평가 | 같은 run의 `candidates.jsonl` 중 `partition=dev` 399개와 참조 이미지. |
| ① 후속 학습 후보 | `runs/visual_evidence_preference_20261205_reaudit_v5/delivery/train.en.jsonl` 5,797쌍과 참조 이미지. 고정 개발 이미지군을 대상으로 누출 점검을 한 뒤 학습 split을 확정한다. |
| Geometry3K 원본 | 공식 `train.zip`, `train` 2,101개. 로컬 `/data/research/datasets/geometry3k/train.zip`. SHA256 `e12ee4d2ad85117a4d4279ce46917ac5f2a3aaa2266d4413118b6087a151a95b`. [공식 archive](https://lupantech.github.io/inter-gps/geometry3k/train.zip) |
| We-Math 2.0 원본 | `We-Math/We-Math2.0-Standard`의 **MathBook-Standard** `standard` 5,843개, revision `19064a4b3be262db1fadc952d03b3102acccf942`. 사용한 로컬 Arrow는 `/data/research/datasets/We-Math___we-math2.0-standard/default/0.0.0/19064a4b3be262db1fadc952d03b3102acccf942/we-math2.0-standard-standard.arrow`, SHA256 `5693603a44f7394c11f261884456dbce38e5f2f933947da590e51d6c1a72758b`. [공식 dataset](https://huggingface.co/datasets/We-Math/We-Math2.0-Standard/tree/19064a4b3be262db1fadc952d03b3102acccf942) |
| 최종 평가 | `MathLLMs/MathVision` **test 3,040개**, revision `2837ddb3f13abaf6b3997c12d80753e5470bd46a`, `data/test-00000-of-00001-3532b8d3f1b4047a.parquet` SHA256 `bcb3078a77bd6ee0e4e22135d53b9a48604fcd1b62dec69e279e812ba4dd7d37`. 원본 질문 prompt와 이미지 목록은 `runs/mathvision_premise_20261122_v2/inputs.json`, SHA256 `f42beff37683f874a9d3b4959ef03dc3e70736fb22bf99afb2f00c2e809676d9`. |

세 SFT는 원본 데이터셋 전체를 다시 준비하는 대신 해시가 일치하는 export를 읽는다. 원본 자료 재구성에서는 데이터셋 revision뿐 아니라 위의 로컬 파일 버전까지 확인한다. 특히 We-Math Arrow와 Hugging Face Parquet는 저장 형식과 바이트 해시가 다르다.

## 관찰한 현상과 근거

| 결과 | 실험과 해석 범위 |
| --- | --- |
| **첫 언급 전에 그림 내용이 영향을 준다** | Qwen3-VL-4B-Thinking에서 풀이 토큰을 고정하고 한 시각 사실만 수정한 이미지와 의미 보존 편집을 비교했다. 49/49에서 출력 선호가 수정 사실로 이동했고, 검사 가능한 46/46에서 첫 언급보다 8토큰 이상 앞서 효과가 나타났다. 짧은 자유 생성은 46/49에서 변경 사실을 썼다. 최초의 판독 시점은 열려 있다. [Stage 3A](../outputs/stage3a/summaries/stage3a_summary.md) |
| **이미지 위치의 K/V가 뒤의 추론에 정보를 전달한다** | 고정된 풀이에서 이후 토큰이 접근하는 이미지 위치의 K/V만 36개 언어 레이어에서 바꾸면 49/49에서 사실 선호가 양방향으로 바뀌었다. MathVerse의 별도 두 레이어·헤드·시점 조합에서 목표 영역의 V만 바꾸면 K+V에 가까운 효과, K만 바꾸면 작은 효과가 있었다. 여러 최근 쿼리에서 목표 영역의 가중 V 기여를 제거할수록 원래 선호가 더 줄었다. Value는 attention의 벡터이며, V 우세 결론은 시험한 경로와 국소 수치 단서에 해당한다. [K/V 교체](../outputs/stage3b2/summaries/stage3b2_summary.md) · [K/V 분해](../outputs/stage3b7r/summaries/stage3b7r_summary.md) · [최근 쿼리 개입](../outputs/stage3c4/summaries/stage3c4_summary.md) |
| **풀이에서 시각적 요구가 바뀌면 이전 단서를 다시 이용할 수 있다** | MathVerse 48문항의 A → B → A 지점에서 최근 쿼리의 A 또는 B 영역 가중 V 기여를 제거했다. 최근 두 쿼리에서 36/48, 여덟 쿼리에서 30/48이 예측한 순서를 보였다. 별도 24문항에서 A/B 편집과 sham을 고정 텍스트에서 비교하면 세 시점 모두 과제 관련 단서 편집이 가장 큰 효과를 냈다. 자연 2B 풀이의 영상 재요구 후보 26/224는 주석과 attention을 사용한 관찰 자료다. [Stage 4A](../outputs/stage4a/summaries/stage4a_summary.md) · [Stage 10B](../outputs/stage10b/v1/stage10b_summary.md) |
| **시각 근거가 텍스트에 잘 남으면 이후 직접 이미지 없이도 풀 수 있다** | 원본에서 맞힌 합성 색·모양 세기 24문항의 동일한 풀이를 시점별로 끊었다. 첫 관찰 직후에는 이미지 토큰 접근 차단 13/24, 텍스트만 새로 이어 풀기 8/24였다. 필요한 증거를 다 쓴 직후에는 각각 23/24, 19/24였고, 합계 직후에는 24/24, 23/24였다. 완성된 텍스트의 시각 관찰을 편집한 뒤 이미지 없이 이어 풀면 9/12가 바뀐 답을 따랐다. 접근 차단에서는 기존 캐시가 남으므로 텍스트만 재실행한 실험이 따로 중요하다. 자연 MathVision에서 증거 완성, 첫 답 도출, `</think>` 직후 중 언제 충분한지는 열린 문제다. [Stage 10A-R](../outputs/stage10ar/v1/stage10ar_summary.md) · [MathVision 전환 시점 설계](../plan/mathvision_think_boundary_design_v1.md) |
| **다른 모델의 더 나은 풀이 텍스트를 활용할 수 있다** | 선별된 MathVision 5문항에서 첫 답 후보 이전 Thinking 풀이를 이미지 없이 Instruct에 주고 이어 풀게 했다. 질문만 0/5, 비교 CoT prefix 1/5, 해당 문제 Thinking prefix 4/5, 다른 문제의 Thinking 풀이 0/5였다. 세 생성 중 둘 이상 맞힌 문항을 성공으로 셌다. 선택 사례의 결과이며, 넓은 재현 군과 한 단계로의 효과 국소화는 아직 부족하다. [Stage 12U-S](../outputs/stage12us/v1/stage12us_summary.md) · [반복 및 한계](research_history_key_findings_2026-11-19.md#5-evidence-supply-and-downstream-reasoning-both-matter) |
| **검증된 시각 근거를 공급하면 기본 오답 일부를 회복한다** | MathVision에서 1,000개 source-eligible 문항군을 선정해 그림을 빼고 필요한 증거 `E*`를 텍스트로 줬다. Thinking에서 비교 가능한 기본 오답 416개 중 306개가 회복됐고, 기본 정답 중 30개가 오답으로 바뀌었다. Instruct의 회복은 234/418이었다. 동일 `E*`에서도 Thinking의 우위는 공통 채점 926쌍에서 +14.69%p였다. 증거 공급은 판독 부담, 관계 명시, 맥락 표현을 함께 개선한다. 인지 오류 빈도와 작은 모델의 순수 지각 손실을 추정하는 개입은 아니다. [Stage 14B](../outputs/stage14b/summaries/stage14b_final_summary.md) · [Thinking 회복 분석](thinking_math_failure_audit/thinking_failure_analysis_20261122.md#6-evidence-supply-followups-distinguish-opportunity-from-persistent-failure) |

우리가 가장 잘 뒷받침한 문제는 **개별 단서를 읽어도 무엇에 속하고 어떻게 연결되는지 틀려 수학적 전제가 잘못될 수 있다**는 것이다. MathVision 2693은 `6cm`, `8cm`를 읽고도 지름과 축 길이를 반대로 배정했다. 이후 절단 도형 해석에서도 별도 오류가 있었다. 2239에서는 나선의 국소 이동을 읽었지만 보이는 행을 전체 격자의 잘못된 행에 대응시켰다. 다른 대표 유형은 그래프 선의 가짜 교차 연결, 영역 경계 소속, 축·범례와 값의 대응이다. 원본 특성에 따라 고른 MathVision 150문항의 979개 시각 사실에서 관찰된 Thinking의 가중 오독·오대응률은 국소 충분 4.16%, 국소와 전역 필요 14.93%, 전역 필요 18.88%였다. 언급되지 않은 사실은 오독으로 세지 않았고 벤치마크 범주별 정답률에는 수학 난도도 섞인다. MathVerse 같은 788개 문항군에서 Text Dominant 오답률 17.0%, Vision Only 28.6%였으나, 이미지에서 질문·선택지까지 읽는 부담과 일부 문항의 버전 동등성도 다르다. [수학 오답 감사와 사례](thinking_math_failure_audit/index.md) · [전역 난이도 분석](../outputs/stage14d0_visual_difficulty/v2/report.md) · [이미지와 풀이 추가 사례](research_session_handoff_2026-11-27.md#5-기본-thinking-모델은-어떤-수학-문제에서-틀리는가)

**근거 확보는 두 능력으로 진단한다.** 현재 풀이에 필요한 사실을 정하는 일과, 그 사실을 원본의 대상·위치·관계에 정확히 대응시키는 일이다. 일부 답은 그 뒤의 수학적 활용에서도 실패한다. 명시된 관계 오독에는 직접 증거가 있다. 무엇을 봐야 할지 몰라서 사실을 언급하지 않았다고 추정하려면 질문만 주기, 확인할 관계만 지정하기, 정확한 관계까지 주기의 별도 비교가 필요하다. 작은 모델에 올바른 근거를 줘 맞히는 사례는 확보 단계가 개선될 여지를 지지한다. 동일 조건의 크기 비교 없이 모델 크기 효과까지 추정할 수는 없다.

## 라벨 설계와 검증

소스는 **Geometry3K train 2,101개**와 **We-Math 2.0 MathBook-Standard 5,843개**, 총 **7,944개**다. 학습 텍스트는 영어다. 원본 질문·그림·선택지를 유지하고, 생성과 독립 검수에서 원본 일치, 질문 관련성, 계산에 필요한 충분성 및 정답 누설을 함께 확인했다. 라벨 단계에서는 학습할 시각 전제를 정답과 구분했다. SFT 최종 답안은 검수된 풀이와 공식 정답도 포함한다.

| 번호 | 라벨과 의미 | 현재 학습 파일 |
| --- | --- | --- |
| **② `visual_premise`** | 계산이나 증명에 필요한 사실을 대상과 함께 적는다. 예를 들어 `AB and BC have matching single tick marks.` | `outputs/visual_evidence_full_20261203/delivery/training/premise.en.jsonl` 5,625개 |
| **③ `visual_support`** | ②를 원본의 어디에서 어떻게 확인하는지 적는다. 예를 들어 `The same single slash crosses the interiors of AB and BC.` 이 문장은 stroke의 위치와 역할을 확인하게 한다. | 같은 디렉터리 `premise_support.en.jsonl` 5,625개 중 독립적으로 확인된 추가 근거 4,003개. 나머지는 ②와 동일 |
| **① 선호쌍** | 같은 그림과 질문에서 정확한 시각 전제 `chosen`과 하나의 결정적 대응만 틀린 그럴듯한 `rejected`를 짝짓는다. 예를 들어 같은 두 숫자의 지름·축 길이 역할을 바꾼다. 정답 계산과 시각적 판독을 구분한다. | `runs/visual_evidence_preference_20261205_reaudit_v5/delivery/train.en.jsonl` 5,797쌍. 스키마 `id, prompt, chosen, rejected` |

②의 5,625개는 Geometry3K 1,929개, MathBook 3,696개다. 제외 2,319개의 사유는 원본 문제 1,489, 필요한 시각 근거 없음 581, 직접 읽으면 그대로 답 235, 검토 미해결 14다. ③은 `label_pairs.en.jsonl`이나 내부 audit에 문구가 있다는 사실만으로 학습 대상이 되지 않는다. 승인된 두 export 간 실제 차이를 사용한다. 두 데이터셋의 원래 라이선스와 배포 조건은 데이터 공개 시 확인한다. 생성·심사·내보내기는 [라벨링 코드](../scripts/visual_evidence_labels/)와 [선호쌍 코드](../scripts/visual_evidence_preference/)에 있다.

①은 최초 검수본 5,629쌍을 보존하고 168쌍을 추가했다. 추가분은 결합 관계(binding) 85, 영역 43, 연결 40이며, Geometry3K 66과 MathBook 102다. 50쌍은 실제로 같은 문항에서 관찰된 구체적 4B 오독을 재현한다. 총 3,845문항에서 쌍이 있으며 그림·질문·선택지 조합 하나당 최대 세 쌍이다. 원본과 추론을 보는 검수, 이미지 없이 양쪽을 보는 검수, 중복/의미 동등성 검사를 거쳤다. 검토 500개 모두 완료했고, 최종 export에 대해 2B와 4B의 템플릿 및 실제 이미지 텐서 로딩을 확인했다. 검수 증빙은 `delivery/{verification,new_pair_loader_checks}.json`, `verified_pairs.jsonl`과 `added_verified_pairs.jsonl`에 있다.

**4B 진단을 활용한 방식.** 15128에서 자유 풀이 5,625개와 초기 선호쌍 5,629개의 이미지 포함/텍스트 전용 A/B를 이미 생성했다. 강제 비교 정확도는 4,969/5,629(88.28%) 대 2,811/5,629(49.94%), +38.34%p, 이미지 단위 95% CI [37.18, 39.43]였다. 직접 비교에서 그림이 유효하다는 진단이며 모델이 자유 풀이 중 관계의 필요성을 스스로 찾는지까지 측정하지 않는다. 처음 자유 풀이 검수에는 답변 일부만 넘기는 버그가 있었다. 저장된 전체 답변으로 5,625개를 다시 채점하고 616개 오답·미결정의 전체 추론과 원본 이미지를 확인했다. 수정 결과 **5,009 정답, 581 오답, 35 채점 불가**였고, 308개가 오답에서 정답으로 바뀌었다. 최종까지 남은 근거 확인 가능 시각 오류 471개에서 영역 67/312, 연결 95/584, 대응 256/3,936이 보강 우선순위였다. 새 4B 추론을 요구하지 않는 파일 기반 진단이다. 이 수치는 학습 소스에서 얻었으므로 2B의 평가 점수나 MathVision 일반화 결과와 혼용하지 않는다. [진단 및 보강 상태](../workspace/workflow_state.md)

## 학습 비교와 그 이유

| 조건 | 동일한 이미지와 질문을 학습할 때 모델이 생성하는 답안 |
| --- | --- |
| 일반 풀이 SFT | 검수된 일반 풀이 → 공식 정답 |
| ② SFT | 검수된 시각 전제 → 동일 풀이 → 동일 정답 |
| ②+③ SFT | 검수된 시각 전제 + 원본 확인 근거 → 동일 풀이 → 동일 정답 |

세 조건의 입출력 계약은 [records.py](../scripts/visual_evidence_sft/records.py)에 있다. ③이 실제 추가된 4,003개에서 중복 및 포맷을 검사하고 **학습 후보 3,590개와 개발 399개**를 이미지 패밀리 단위로 동결했다. 학습 후보의 수학 풀이를 정답 없이 생성하고, 독립적으로 원본 및 공식 정답과 대조해 검수·수정한 **3,348개**를 모든 arm에서 공유한다. 학습은 Geometry3K 1,391와 MathBook 1,957, 개발은 Geometry3K 160과 MathBook 239다. 모델은 입력으로 이미지와 질문만 받고 네이티브 Qwen Thinking 순서로 `<think>` 안에 풀이, 뒤에 `\boxed{}` 정답을 생성한다. Prompt, 이미지 입력 토큰, padding에는 loss를 주지 않는다. ②에 의해 같은 풀이에서 관계를 먼저 회수하도록 가르칠 수 있는지, ③의 원본 확인 위치가 값·대상 뒤바뀜을 줄이는지 각각 대응시켜 본다. 세 조건의 문항과 업데이트 수는 같고 감독 토큰 수는 달라진다. 현재 세 비교로는 학습 내용과 출력 길이 효과가 함께 들어간다.

공통 조리법은 Qwen3-VL-2B-Thinking 공식 체크포인트에서 BF16, SDPA, 비전과 base 동결, 모든 language decoder attention/MLP projection에 LoRA rank 16/alpha 32/dropout .05, fused AdamW, LR 1e-4, 5% warmup, cosine decay, weight decay .01, clip 1.0, seed 42, 1 epoch이다. H100 8개에서 microbatch 1과 accumulation 4로 유효 배치 32, 시퀀스 상한 8,192를 쓰며 넘치면 실패시킨다. 큰 실행 전 CPU 원본 형식, masking, 텐서, loss/backward, LoRA와 저장·로드를 확인했다. 각 GPU 잡은 실행 전에 다시 1 step DDP smoke를 거친다. 설정은 한 번의 공정한 비교에 적합한 초기값으로 고정했고, 현재 2B 자료에 대한 최적화 결과는 아직 없다. [SFT 프로토콜](../plan/visual_evidence_sft_20261205.md) · [Qwen dense LoRA 사례](https://github.com/modelscope/ms-swift/blob/main/docs/source_en/BestPractices/Qwen3-VL-Best-Practice.md#dense-models) · [Qwen 학습 설정](https://github.com/QwenLM/Qwen3-VL/blob/main/qwen-vl-finetune/README.md#training-script)

**평가.** 최종 epoch 어댑터 3개와 미학습 2B를 같은 이미지·질문으로 자유 생성한다. 먼저 독립 이미지 패밀리의 개발 399개, 이어 고정 프로토콜의 MathVision 전체 3,040개를 평가한다. MathVision은 canonical 입력과 `lmms-eval` 표준 채점기를 쓰며, seed 42, temperature 1, top-p .95, top-k 20, 최대 생성 40,960이다. 정답률, arm 간 paired gain, 회복·회귀 수, 이미지 패밀리 bootstrap CI, 길이 상한·미완료를 함께 기록한다. MathBook 개발의 open TeX에는 정규화 동일성 허용을 덧붙였다. MathVision은 과거 방법 개발에 여러 번 사용했다. 현재 평가 프로토콜을 고정하고 추가 방법 선택은 개발셋에서 수행한다. 새 벤치마크나 untouched split로 전이를 검증할 때는 먼저 학습 이미지·유사 문항 오염을 점검한다. [평가 코드](../scripts/visual_evidence_sft/evaluate.py)

**① 후속 학습.** 별도로 승인된 범위에서, 같은 SFT 체크포인트와 같은 데이터/예산을 기준으로 ① 선호학습과 `chosen`-only 추가 SFT를 비교하는 것이 해석 가능한 첫 설계다. 기존 399개 개발 문항과 관련된 이미지·유사 질문은 ① 학습에서 빼고, 선호쌍 안에서 가치 있는 순위가 실제 그림을 보고 얻어지는지 이미지 포함/제거 쌍으로 본다. 틀린 전제의 길이, 말투, 선호 위치와 같은 텍스트 단서만 이용하는지 감사한다. ①에서 선호 마진이 개선돼도 같은 이미지·질문의 자유풀이 점수와 관계 오류가 같이 개선되는지 확인한다. DPO는 후보이며 visual grounding 목적의 가중치, 기준 모델, 배치와 최종 적용할 체크포인트는 별도 설계가 필요하다. 세 SFT와 ①을 함께 섞어 첫 결과의 원인을 모호하게 만들지 않는다.

## 참고 연구와 가져온 설계

- **Distilling Step-by-Step!** 작은 학생에 정답과 teacher rationale을 학습시킨 접근이다. 여기서는 영역을 길게 묘사하는 대신 계산에 필요한 전제를 검증하고, 같은 풀이 앞에 붙여 추가 감독의 효과를 본다. **Small Models Struggle to Learn from Strong Reasoners**는 짧고 긴 풀이의 혼합에 이점을 보고했다. 우리가 가져온 질문은 설명을 늘리는 양이 아니라 그림 속 확인 근거의 구체성이 학생에게 도움이 되는가이다. 현재 두 SFT는 혼합 길이 학습의 복제가 아니다. [Distilling Step-by-Step!](https://aclanthology.org/2023.findings-acl.507/) · [Small Models Struggle to Learn from Strong Reasoners](https://arxiv.org/abs/2502.12143)
- **RISE**는 학생이 내는 초기 풀이와 실수를 바탕으로 반복적 자기수정을 학습시켰다. ①은 학생에게서 실제 발생한 관계 오류로 선호쌍을 보강하는 아이디어를 쓴다. 다단계 자기수정 데이터나 정책학습을 그대로 가져오지는 않았다. **mDPO / V-DPO**는 텍스트 쌍의 선호를 학습해도 이미지를 충분히 사용한다는 보장이 없다는 문제를 다룬다. ①에 이미지 포함/제거 검사를 두는 이유다. [RISE](https://arxiv.org/abs/2407.18219) · [mDPO](https://arxiv.org/abs/2406.11839) · [V-DPO](https://arxiv.org/abs/2411.02712)
- **Qwen3-VL**, **From Seeing to Thinking**, **On Asymmetric Optimization**. Qwen은 long-CoT SFT와 RL 등의 후학습을 공개했다. 분리 후학습과 비대칭 연구는 지각과 추론에 다른 신호가 도움이 될 수 있음을 각각 보여준다. 특히 논문의 SFT 토큰 불균형, RL 최종 보상 문제는 관계 오류가 충분히 직접 감독되지 않을 가능성을 동기화한다. 현재 Qwen3-VL-2B의 수학 관계에 대한 학습 신호 부족은 가설이다. [Qwen 기술 보고서 §4](https://arxiv.org/html/2511.21631v2#S4) · [From Seeing to Thinking](https://proceedings.mlr.press/v306/wu26f.html) · [On Asymmetric Optimization](https://arxiv.org/abs/2605.29496)
- **What Keeps Vision-Language Models Looking at the Image?**, **Does Reasoning Improve Seeing?**, **Uncertainty-Guided Lookback**. 첫 논문은 이미지 접근 이력과 텍스트에 표현된 속성이 직접 이미지 접근의 필요성에 영향을 준다는 가까운 연구다. 두 번째는 문항과 생성 길이에 따른 Thinking의 이득을 조사한다. Lookback은 불확실성에서 다시 보기를 개입한다. 우리의 별도 제한적 greedy 재현에서는 56.18%에서 55.07%로 내려가고 정답 미완료가 늘었다. 서로 다른 프로토콜이므로 논문 전체 재현으로 해석할 수 없다. SAVA와 후속 재관찰에서도 안정적 개선이 확인되지 않았다. 다시 보라는 요청에 그치면 모델이 필요한 관계를 정하고 확인하는 부담은 그대로 남는다. [이미지 접근](https://arxiv.org/abs/2607.12815) · [Thinking의 이득](https://proceedings.mlr.press/v306/bi26d.html) · [Lookback](https://arxiv.org/abs/2511.15613) · [내부 실험 상태](../workspace/workflow_state.md)
- **Thinking with Visual Primitives**는 상자와 경로 좌표를 학습시키고, 세기·추적·미로에서 위치와 경로를 명시적으로 다루는 접근이다. 수학에서도 치수선의 양 끝이나 교차점 판독에는 유용할 수 있다. 2693처럼 어느 선이 지름인지 판독하고 그 길이를 반지름으로 바꿔 식에 쓰는 문제에서는 위치, 수학량의 역할과 적용을 함께 봐야 한다. 이 구분은 전이 가설이다. 원 논문에 위치를 의미 판단에 쓰는 성공 사례가 있고, MathVision 전체에서의 비교는 아직 수행하지 않았다. [Visual Primitives](https://www.alphaxiv.org/abs/2604.visual-primitives.md) · [비교와 추가 선행연구](research_session_handoff_2026-11-27.md#8-thinking-with-visual-primitives와-우리-연구의-차이)

## 새 서버에서 복원하고 다시 시작하기

2026년 12월 6일 A6000 서버에서 세 SFT와 MathVision 평가를 모두 완료했다. 해당 실행부터 이어가려면 최신 결과와 산출물 위치를 확인한다. [실험 결과](visual_evidence_sft_results_2026-12-06.md) · [완료 실행 인계](../outputs/visual_evidence_sft_20261206/README.md)

**코드·연구 문서는 GitHub, 라벨과 참조 이미지는 rsync.** 라벨 파일을 Git에 넣으면 이미지 참조를 함께 복원하지 못하고 원본 데이터와 대형 파생물의 버전 관리가 엉킨다. 아래 번들은 실제 입력이 참조하는 그림, 라벨, 검증 결과, 동결된 SFT 입력, 선택적으로 MathVision 평가 이미지까지 보존한다. 원본 ZIP/Arrow, 모델, `.venv`, 소스 Slurm 실행 디렉터리 전체는 번들 범위 밖이다. 두 서버 사이에 번갈아 복사할 때 완료된 run ID와 SHA256으로 출처를 고정하고 활성 run에 덮어쓰지 않는다.

1. **대상 서버에서 동일 Git 커밋을 체크아웃한다.** 기존 로컬 `AGENTS.md`에 별도 정책이 있으면 pull 전에 백업하고, 다른 서버의 경로·Slurm 정책은 로컬 `AGENTS.override.md` 또는 환경 기록에 둔다. 저장소 루트는 새 서버에서 사용자와 합의된 경로를 사용한다. GPU 요청은 Slurm으로만 한다. 기존 모델은 `/data/research/models`, 원본 데이터는 `/data/research/datasets`를 먼저 확인한다. Geometry3K 원본은 `geometry3k/train.zip`, MathBook 원본은 `We-Math___we-math2.0-standard` 아래 Arrow이다. 준비된 번들로 학습할 때 원본 두 데이터셋의 재다운로드는 필요 없다.

2. **원본 서버에서 검증된 파일 목록으로 전송한다.** 아래 `target` 및 `dest`를 실제 SSH 접속명과 이미 clone한 절대 경로로 지정한다. 원본에 생성된 manifest를 재사용하거나 새 이름을 사용한다. 전체 MathVision 평가도 진행할 때 `--include-mathvision`으로 생성한다.

   ```bash
   bundle=runs/transfer_visual_evidence_20261205
   # 새 목록을 만들 때만 실행한다.
   .venv/bin/python -B scripts/visual_evidence_sft/handoff_manifest.py "$bundle" --include-mathvision

   target='user@new-server'
   dest='/path/to/reasoning'
   rsync -a --checksum --dry-run --files-from="$bundle/files.txt" ./ "$target:$dest/"
   rsync -a --checksum --files-from="$bundle/files.txt" ./ "$target:$dest/"
   rsync -aR "$bundle/files.txt" "$bundle/SHA256SUMS" "$bundle/summary.json" "$target:$dest/"
   ```

   대상 저장소 루트에서 `sha256sum -c --quiet runs/transfer_visual_evidence_20261205/SHA256SUMS`로 검사한다. 검증한 전체 번들의 SHA256 비교는 **9,360개 파일, 561,897,452 bytes**다. 핵심 데이터 해시는 다음과 같다.

   | 입력 | SHA256 |
   | --- | --- |
   | ② `premise.en.jsonl` | `376e6a0b53474f92e3eab5c1f4c99a55e1649ba56c29f5146e5588e3f3621116` |
   | ②+③ `premise_support.en.jsonl` | `0c352f5514a911a847e9762e42da56ff88c0fa5e140ef56a0d908f66429a7297` |
   | ① `train.en.jsonl` | `5cb6c5b0f5166e0a5554be5930f619b4dfc1d4527c34d6c41224953f054a1b6d` |
   | SFT `candidates.jsonl` | `25538b073b91760009ae17804a56a19b67a5ac3484f37755301848e4a060534c` |
   | SFT `answers/reviewed.jsonl` | `c4fe7b1e715ad67806ce49f3e0273039c5d76280723c520edc7791bbb0ce7c70` |

3. **대상 서버의 런타임과 체크포인트를 준비한다.** 호환되는 드라이버와 GPU를 확인한다. .venv를 이미 쓰고 있다면 설치 전에 패키지 버전을 비교한다. 스냅샷은 Python 3.12.7이다. launcher는 체크포인트를 `/data/research/models/Qwen3-VL-2B-Thinking`에서 읽는다. 공식 revision은 `33e0ad94c327808ebc7d3bbc97e78e600f1eeecd`, `model.safetensors` SHA256은 `d889ae8b5bffcfce115bc64e47601b1e90ce44b1d9f40ed78e620fd22417d888`이다. 대상 경로에 없는 경우 공식 Hugging Face snapshot을 이 revision으로 내려받거나 동일 해시의 기존 파일을 연결한다. MathVision 평가에는 `MathLLMs/MathVision` revision `2837ddb3f13abaf6b3997c12d80753e5470bd46a`의 test parquet이 별도로 필요하다. 고정 위치와 SHA256은 `frozen_data.json`의 `mathvision`, `mathvision_sha256`이다. 새 서버의 parquet 위치가 다른 경우 다음 단계의 새 run 복사본에서 해당 경로만 바꾸고 해시를 보존한다.

   ```bash
   uv venv --python 3.12 .venv   # .venv가 없을 때 실행
   uv pip install --python .venv/bin/python -r infra/requirements-visual-evidence-sft.txt
   ve_ckpt=/data/research/models/Qwen3-VL-2B-Thinking
   # 체크포인트가 없을 때만 내려받는다.
   .venv/bin/hf download Qwen/Qwen3-VL-2B-Thinking \
     --revision 33e0ad94c327808ebc7d3bbc97e78e600f1eeecd --local-dir "$ve_ckpt"
   ve_ckpt_hashes="$PWD/infra/visual-evidence-sft-checkpoint.sha256"
   (cd "$ve_ckpt" && sha256sum -c "$ve_ckpt_hashes")

   vendor=runs/mathvision_premise_20261122_v2/vendor/lmms-eval
   mkdir -p "$(dirname "$vendor")"
   git clone https://github.com/EvolvingLMMs-Lab/lmms-eval.git "$vendor"
   git -C "$vendor" checkout --detach c969af54173a5b5393a6dfe8304dd87423fc9388
   .venv/bin/python -B -m unittest discover -s tests/visual_evidence_sft
   .venv/bin/python -B -m unittest discover -s tests/visual_evidence_preference
   ```

   고정된 MathVision parquet이 없을 때는 아래처럼 가져온다. `test.parquet`는 공식 parquet의 로컬 파일명이다.

   ```bash
   ve_mathvision_rev=2837ddb3f13abaf6b3997c12d80753e5470bd46a
   ve_mathvision_dir="/data/research/datasets/MathLLMs___MathVision/$ve_mathvision_rev"
   ve_test_parquet=data/test-00000-of-00001-3532b8d3f1b4047a.parquet
   .venv/bin/hf download --repo-type dataset MathLLMs/MathVision "$ve_test_parquet" \
     --revision "$ve_mathvision_rev" --local-dir "$ve_mathvision_dir"
   cp "$ve_mathvision_dir/$ve_test_parquet" "$ve_mathvision_dir/test.parquet"
   (cd "$ve_mathvision_dir" && printf '%s  %s\n' \
     bcb3078a77bd6ee0e4e22135d53b9a48604fcd1b62dec69e279e812ba4dd7d37 test.parquet | sha256sum -c)
   ```

4. **데이터를 새 run ID로 복사하고 세 SFT를 실행한다.** 이름 예시의 `newserver`를 실제 실행 식별자로 바꾼다. `sinfo`, `squeue`, 해당 서버의 GPU 정책과 아래 preview에서 파티션 `gpu`, QoS `gpu-large`, 단일 노드 8 H100, CPU 64, 메모리 150G와 승인된 시간을 확인한다. Slurm 이름과 자원이 다르면 새 서버 런처의 할당 인자부터 적용하고 변경한 값을 run에 기록한다. 같아야 하는 계산 조건은 모델, split, seed, 데이터 순서, 학습량, per-device batch와 동일 optimizer다. 경로를 바꿔야 한다면 대상 환경에 맞는 연결이나 로컬 구성을 쓰고 GPU 전에 로더를 재검증한다.

   ```bash
   src="$PWD/runs/visual_evidence_sft_20261205"
   run="$PWD/runs/visual_evidence_sft_20261205_newserver"
   mkdir "$run"
   cp "$src/candidates.jsonl" "$src/frozen_data.json" "$run/"
   cp -r "$src/answers" "$src/smoke" "$run/"

   .venv/bin/python -B scripts/visual_evidence_sft/verify.py "$run" full
   .venv/bin/python -B scripts/visual_evidence_sft/launch.py "$run" fit \
     --archived-diagnostic --minutes 4320 --preview

   # 아래부터 대상 서버의 승인된 Slurm 실행
   .venv/bin/python -B scripts/visual_evidence_sft/launch.py "$run" fit \
     --archived-diagnostic --minutes 4320
   .venv/bin/python -B "$run/code/visual_evidence_sft/launch.py" "$run" release
   ```

   `--archived-diagnostic`는 대상 서버의 실제 잡 세 개를 별도 발급하고, 이식된 4B 추론 및 수정 감사 기록과 복원된 2B 로더 상태를 확인한다. 소스 서버의 debug나 4B 진단을 다시 돌릴 필요는 없다. `launch.json`, `jobs-fit.json`, 각 arm의 submission receipt와 `fit_release.json`은 새 서버가 새로 기록한다. `fit/*/complete.json`, 어댑터 SHA, `first_gradients.json`, GPU 로그와 실제 실행 종료를 확인한 뒤 `dev`, `mathvision` action을 각각 preview한 후 평가 잡을 진행한다. 예를 들어 `launch.py "$run" dev --minutes <승인된_분>`이다. 새 서버에서 완료되면 Git에는 비교·해석과 상태만 남기고, 필요할 때만 해당 run의 어댑터·검증 기록·생성물을 immutable한 경로로 rsync한다.

## 새 세션에 붙일 요청

> AGENTS.md와 reports/research_handoff_2026-12-05.md를 읽어줘. 원본 서버의 15134/15135/15136은 유지하고, 이 서버에서 일반 풀이·②·②+③ Qwen3-VL-2B-Thinking SFT 세 잡을 같은 기준으로 준비해줘. rsync로 복원한 라벨, 이미지, SFT 자료와 4B 진단 기록을 해시로 확인하고, 새 run ID와 이 서버의 Slurm 설정을 사용해줘. 평가에서는 미학습 2B를 포함해서 전 조건을 비교해줘. ①에는 검수된 5,797쌍이 있으며 선호 학습은 별도 단계로 설계하고 진행하자.
