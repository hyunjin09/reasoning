# 2B 시각 근거 SFT 서버 인계

세 어댑터의 3,348문항 학습과 MathVision test 3,040문항 평가를 완료했다. 기존 프롬프트에서 미학습 2B는 46.38%, 어댑터는 12.07~13.45%였다. 유형별 프롬프트로 주관식 A~E 단독 응답을 모델별 1~3건까지 줄였고, 최고 전체 점수는 17.89%였다. 미학습 2B의 유형별 프롬프트 점수는 미측정이다. [상세 결과와 해석](../../reports/visual_evidence_sft_results_2026-12-06.md) · [워크플로 상태](../../workspace/workflow_state.md)

## 새 클론에서 바로 읽을 자료

- [metrics.json](metrics.json)에 원래 프롬프트 평가, 개발셋 프롬프트 비교, 유형별 재평가, 학습 모니터링, 4B 교사 감사와 2B 퇴행 진단을 담았다. 결과표와 가설을 검토하는 데는 Git 클론만 필요하다.
- [archive.sha256](archive.sha256)은 보관 서버의 어댑터, 학습 데이터, 문항별 채점과 핵심 기록 49개에 대한 체크섬이다. 기록의 최상위 폴더명은 실행 ID다. 본 보고서의 `runs/` 링크 중 보관본을 가리키는 링크는 해당 산출물을 복원한 뒤 열린다.
- [12월 5일 인계](../../reports/research_handoff_2026-12-05.md)에 원본 이미지, 라벨, MathVision 입력과 체크포인트 복원 절차가 있다. 당시 실행 안내에는 원본 서버의 Slurm 설정이 들어 있다. 이번 A6000 실행은 로컬 `torchrun`과 GPU별 평가 워커를 사용했다.

## 보관본에서 이어받기

완료 실행의 원본은 A6000 서버 `aix-server-gpu2`의 `/mnt/aix23603/reasoning/outputs/`에 있다. 새 서버의 저장소 루트에서 실행한다. 접속 환경에 맞게 `archive_source`에 실제 SSH 별칭을 넣거나, 공유 마운트를 볼 수 있으면 로컬 디렉터리 경로를 넣는다. `artifact_store`는 새 서버의 연구용 저장 경로로 지정한다.

```bash
archive_source='aix-server-gpu2:/mnt/aix23603/reasoning/outputs'
artifact_store='/path/to/research-storage/visual-evidence-sft-20261206'
manifest="$PWD/outputs/visual_evidence_sft_20261206/archive.sha256"

mkdir -p "$artifact_store" runs
rsync -aL --files-from=<(cut -c 67- "$manifest") "$archive_source/" "$artifact_store/"
(cd "$artifact_store" && sha256sum --quiet --check "$manifest")

while IFS= read -r run_id; do
  if [[ ! -e "runs/$run_id" && ! -L "runs/$run_id" ]]; then
    ln -s "$artifact_store/$run_id" "runs/$run_id"
  fi
done < <(cut -c 67- "$manifest" | cut -d/ -f1 | sort -u)
```

원시 응답은 `visual_evidence_sft_20261205_a6000_r1_eval_r3/evaluation/mathvision/predictions/`와 `visual_evidence_mathvision_typed_20261206_r1/evaluation/mathvision/predictions/`에 있다. 재채점 시에는 해당 원시 응답, 유형별 실행의 `run.sh`·`code/`, 고정된 MathVision 입력과 채점기, 런타임도 복원한다. 기존 50·100스텝 중간 체크포인트와 개발 응답 원문은 학습 실행의 `fit/<arm>/checkpoint-*/` 및 `monitoring/<arm>/`에 있다. 실행 스냅샷과 입력 기록에 당시 서버의 절대 경로가 남아 있으므로 새 서버에서 재실행할 때는 별도 실행 사본에서 경로를 매핑한다. 집계와 문항별 채점을 분석하는 데는 모델을 다시 실행할 필요가 없다.

## 후속 연구의 출발점

현재 증거로는 세 조건에 공통인 짧은 교사 풀이와 빠른 종료가 우선 조사 대상이다. 풀이 압축, 교사의 입력, 학습률, 데이터 구성의 개별 효과는 검증 전이다. 다음 후보는 **같은 4B 이미지 기반 정답 풀이의 압축본과 원문을 고정된 문항에서 비교**하는 실험이다.

1. 4B 감사와 학습셋은 3,348개 ID가 대응한다. 교사 정답 2,936개부터 원래 풀이를 확인한다. 현재 이관본의 `runs/visual_evidence_preference_20261205_reaudit_v5/diagnostics/item_audit.jsonl`에는 최종 답 판정, 추론 길이와 원시 텍스트 해시인 `raw_sha256`이 있다. 원시 풀이와 요청은 이전 서버의 `runs/visual_evidence_preference_20261203_v4/gpu/`와 `diagnostics/requests.json`에서 찾는다. [원시 응답 ID 규칙](../../scripts/visual_evidence_preference/infer.py) · [감사 해시 계산](../../scripts/visual_evidence_preference/reaudit.py)
2. 보존할 풀이가 기존 시각 전제를 올바른 대상에 연결해 계산에 실제로 사용했는지 확인한다. 같은 학습 문항에서 압축본과 원문을 만든 뒤, 원본 2B·두 조건을 개발셋에서 같은 예산으로 비교하는 설계다. MathVision의 기존 테스트 결과는 진단에 활용하고, 후속 체크포인트 선택은 개발셋 기준으로 한다.
3. 풀이 압축 비교와 ① 선호 학습은 제안 상태다. 새 세션에서는 실험 범위와 예산을 정한 뒤 새 실행 ID로 기록한다. [후속 실험 제안과 한계](../../reports/visual_evidence_sft_results_2026-12-06.md#원인-해석과-후속-실험-제안)
