# skill-creator

**Aerogravity용 스킬 생성·점검 도구.** 반복 작업을 `SKILL.md` 스킬로 만들고, 점검하고, 개선 전 버전을 보관합니다. 핵심 로직은 의존성 없는 Python 단일 스크립트(`scripts/skill_creator.py`)입니다.

> Create, lint and snapshot agent skills (SKILL.md) — scaffold generator, validator and eval template for Aerogravity / Claude Code style skills. Python stdlib only.

## 기능

| 기능 | 명령 |
|---|---|
| 스킬 골격 생성 | `--name --description [--script]` |
| 점검 (`PASS/FAIL` + `WARN`) | `--check <스킬폴더>` |
| 개선 전 스냅샷 보관 | `--snapshot <스킬폴더>` |
| 선택 폴더/파일 | `--refs` (references/), `--assets` (assets/), `--evals` (evals/evals.json) |

`--check` 점검 항목: 프론트매터, name=폴더명, description 길이·트리거 문구, 본문 500줄 초과, `## 사용법` 유무, 템플릿 자리 표시 문구 잔존, 존재하지 않는 `references/`·`scripts/` 링크, 스크립트 실행 권한.

## 설치

```bash
git clone https://github.com/Daehyun04225768/skill-creator.git ~/.aerogravity/skills/skill-creator
```

Python 3 표준 라이브러리만 사용합니다. 기본 출력 위치는 `~/.aerogravity/skills` 입니다(`--out`으로 변경).

## 사용 예시

```bash
S=~/.aerogravity/skills/skill-creator/scripts/skill_creator.py

# 생성
python3 $S --name my-skill --description "하는 일. ○○해줘 요청에 사용." --script my_skill.py --refs --evals

# 점검 (ERR가 있으면 exit 1)
python3 $S --check ~/.aerogravity/skills/my-skill

# 개선 전 스냅샷 -> my-skill-workspace/skill-snapshot/
python3 $S --snapshot ~/.aerogravity/skills/my-skill
```

`--name`은 소문자·숫자·하이픈 2~50자(폴더명과 동일), `--description`은 300자 이내입니다. 에이전트에게는 `"스킬 만들어줘"`, `"스킬 점검해줘"` 같이 요청하면 `SKILL.md`의 절차(의도 파악 → 골격 → 내용 → 점검 → 시험 → 개선)를 따릅니다.

## 출처

Anthropic의 skill-creator(<https://github.com/anthropics/claude-plugins-official> 의 `plugins/skill-creator`, Apache-2.0)의 작업 흐름(의도 파악 → 초안 → 시험 → 개선 반복)을 참고해 **Aerogravity용으로 줄여 다시 쓴 독립 구현**입니다. Anthropic과 제휴·보증 관계가 없습니다.

## 라이선스

GPL-3.0 © 2026 DAEHYUN LEE. You may use and modify this skill, but any distributed copy or modified version must be published under the same GPL-3.0 terms with source, keeping the original copyright notice.

가져다 쓰거나 수정해서 공개하는 경우 같은 GPL-3.0 조건으로 소스와 함께 공개해야 하며 원저작자 표시를 유지해야 합니다. 직접 수정한 부분의 저작권은 수정한 사람에게 있습니다.

원본 Anthropic skill-creator(Apache-2.0)는 흐름만 참고했으며 코드를 복사하지 않았습니다. Apache-2.0은 GPL-3.0과 호환됩니다.
