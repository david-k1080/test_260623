---
name: video-to-skill
description: 영상(YouTube 등)의 자막을 수집·정리해 기존 Claude 스킬(SKILL.md)에 반영할 개선안을 만든다. "영상 정리해서 스킬에 반영", "이 영상에서 스킬에 도움될 부분", "영상 수집", "자막 정리", "스킬 고도화 자료 모아줘" 같은 요청에 사용. 자막 수집은 사용자 PC에서 scripts/collect_transcripts.py로 하고, 이 스킬은 수집된 자막(video-notes/transcripts/)을 읽어 요약→반영안까지 만든다.
---

# video-to-skill

영상 → 자막 → 영상별 요약 → 스킬 반영안(diff 제안). **반영은 사용자 승인 후에만** 한다.

## 전제
- 클라우드 세션은 유튜브가 봇으로 차단하므로 자막을 직접 받지 못한다. 자막 수집은 사용자 PC에서 한다(아래 1단계). 직접 우회 시도 금지.
- 영상 내용을 못 읽었으면 추측해서 정리하지 않는다. 자막 없이는 "읽지 못함"이라고 말한다.

## 1단계 수집 (사용자 PC)
```
pip install -U yt-dlp
python .claude/skills/video-to-skill/scripts/collect_transcripts.py --url <URL>
python .../collect_transcripts.py --urls urls.txt
python .../collect_transcripts.py --search "키워드" --limit 5
```
결과: `video-notes/transcripts/<id>.md` (메타·설명란·챕터·30초 단위 자막), `video-notes/collect_report.json`.
수동 대안: 사용자가 스크립트를 `video-notes/transcripts/`에 .md로 저장하거나 채팅에 붙여넣기. 설명란만 붙여넣은 경우는 자막이 아니므로 알려준다.

## 2단계 영상별 요약
`transcripts/*.md`를 읽고 `templates/summary.md` 형식으로 `video-notes/summaries/<id>.md` 작성.
- 근거에는 `[mm:ss]` 타임스탬프를 붙인다. 자막에 없는 내용은 쓰지 않는다.
- 영상의 주장과 내 해석을 구분한다.

## 3단계 스킬 반영안
요약에서 대상 스킬(`.claude/skills/*/SKILL.md` 또는 사용자가 지정한 스킬)에 도움될 점을 뽑아 `templates/proposal.md` 형식으로 `video-notes/proposals/<스킬명>-<날짜>.md` 작성.
- 항목마다: 반영 위치, 현재 문구, 제안 문구, 근거(영상·타임스탬프), 기대 효과, 위험.
- 이미 있는 내용과 중복이면 제외. 영상 간 충돌하는 조언은 둘 다 적고 판단 근거를 쓴다.
- 우선순위(상/중/하)와 한 줄 이유를 붙인다.

## 4단계 승인 후 반영
사용자가 항목을 승인하면 해당 SKILL.md만 수정한다. 승인 전 SKILL.md 수정 금지. 수정 후 변경 요약 보고.

## 주제별 종합 (선택)
영상이 여러 개면 `video-notes/summaries/_topic-<주제>.md`에 영상 간 공통점·차이를 표로 묶는다.
