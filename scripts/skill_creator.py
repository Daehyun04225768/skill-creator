#!/usr/bin/env python3
"""skill-creator: Aerogravity 스킬 골격 생성 / 점검 / 스냅샷.

사용법:
    생성: python3 skill_creator.py --name my-skill --description "설명" [--script my_skill.py]
          [--refs] [--assets] [--evals] [--out <상위폴더>] [--overwrite]
    점검: python3 skill_creator.py --check <스킬폴더>
    스냅샷: python3 skill_creator.py --snapshot <스킬폴더>   (개선 전 이전 버전 보관)

출력: 마지막에 "=== skill-creator 결과 ===" 블록
"""
import argparse
import json
import os
import re
import shutil
import sys

NAME_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,48}[a-z0-9])?$")
DEFAULT_OUT = os.path.expanduser("~/.aerogravity/skills")
MAX_DESC = 300
MAX_BODY_LINES = 500
TRIGGER_HINTS = ("요청", "때", "use when", "Use when", "해줘")


def fail(msg: str) -> None:
    print(f"에러: {msg}", file=sys.stderr)
    sys.exit(1)


def validate_name(name: str) -> None:
    if not NAME_RE.match(name):
        fail("--name은 소문자·숫자·하이픈만, 2~50자여야 합니다 (시작/끝은 문자·숫자)")
    if name in ("skills", "skill-creator"):
        fail(f"--name '{name}'은 예약된 이름입니다")


def validate_description(desc: str) -> None:
    if not desc.strip():
        fail("--description을 주세요 (무엇을 하는지 + 언제 쓰는지)")
    if len(desc) > MAX_DESC:
        fail(f"--description은 {MAX_DESC}자 이내로 줄여주세요")


def validate_script_name(script: str) -> None:
    if not re.match(r"^[A-Za-z0-9_.\-]+\.py$", script):
        fail("--script는 파일명 하나여야 합니다 (예: my_skill.py)")


SKILL_MD = """---
name: {name}
description: {description}
---
# {title}

(한 단락: 이 스킬이 왜 있는지, 무엇을 대신해 주는지)

## 사용법

```
python3 ~/.aerogravity/skills/{name}/scripts/{script} <인자>
```

- 인자: (사용할 인자)
- 출력: (생성/출력 결과)

## 동작

(입력 → 처리 → 출력 순서로 적는다. 각 단계가 왜 필요한지 이유를 한 줄씩 붙여라.
이유를 알면 에이전트가 예외 상황에서도 알아서 판단한다.)

## 출력 형식

(보고 형식이 정해져 있으면 템플릿으로 적는다. 없으면 이 절을 지워라.)

## 예시

**예시 1:**
입력: (사용자 요청 예)
출력: (기대 결과 예)
{extra}"""

EXTRA_REFS = """
## 참고 자료

- `references/` : 길거나 분기별 상세 문서. 필요할 때만 read_file로 읽는다.
  (300줄이 넘는 파일은 맨 위에 목차를 둔다)
"""

EXTRA_ASSETS = """
## 자산

- `assets/` : 출력에 쓰이는 템플릿·아이콘 등. 내용을 읽지 말고 복사/채우기에 쓴다.
"""

SCRIPT_SKELETON = """#!/usr/bin/env python3
\"\"\"{script_stem}: (역할 한 문장)

출력: (표준 출력/생성 파일)
\"\"\"
import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="{description}")
    # 여기: 인자 정의 (예: parser.add_argument("input"))
    args = parser.parse_args()

    # 여기: 실제 작업(입력 읽기 → 처리 → 결과 출력)

    # 여기: 마지막에 결과 요약(생성 파일, 개수 등)을 print


if __name__ == "__main__":
    main()
"""

EVALS = {
    "skill_name": "",
    "evals": [
        {"id": 1, "prompt": "(실제 사용자가 할 법한 요청 1)",
         "expected_output": "(기대 결과 설명)", "files": []},
        {"id": 2, "prompt": "(실제 사용자가 할 법한 요청 2)",
         "expected_output": "(기대 결과 설명)", "files": []},
    ],
}


def parse_frontmatter(text: str):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    fm = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm, text[m.end():]


def check_skill(path: str) -> None:
    """기존 스킬 점검. 오류(ERR)가 있으면 exit 1, 경고(WARN)만이면 exit 0."""
    path = os.path.abspath(path)
    md = os.path.join(path, "SKILL.md")
    errs, warns = [], []
    if not os.path.isfile(md):
        fail(f"SKILL.md가 없습니다: {md}")
    with open(md, encoding="utf-8") as f:
        text = f.read()
    parsed = parse_frontmatter(text)
    if not parsed:
        errs.append("프론트매터(---로 감싼 name·description)가 없습니다")
        fm, body = {}, text
    else:
        fm, body = parsed
    folder = os.path.basename(path)
    if fm.get("name") != folder:
        errs.append(f"name('{fm.get('name')}')이 폴더명('{folder}')과 다릅니다")
    desc = fm.get("description", "")
    if not desc:
        errs.append("description이 없습니다")
    else:
        if len(desc) > 1024:
            errs.append("description이 1024자를 넘습니다")
        elif len(desc) > MAX_DESC:
            warns.append(f"description이 {MAX_DESC}자를 넘습니다 (현재 {len(desc)}자). 목록에 항상 실리므로 줄이는 편이 좋습니다")
        if not any(h in desc for h in TRIGGER_HINTS):
            warns.append("description에 '언제 쓰는지'(트리거 요청 예)가 없어 호출이 누락될 수 있습니다")
        if len(desc) < 30:
            warns.append("description이 너무 짧습니다. 하는 일 + 쓰는 상황을 함께 적으세요")
    lines = body.count("\n") + 1
    if lines > MAX_BODY_LINES:
        warns.append(f"본문이 {lines}줄입니다. {MAX_BODY_LINES}줄 아래로 줄이고 상세는 references/로 옮기세요")
    if "## 사용법" not in body and "## Usage" not in body:
        warns.append("'## 사용법' 절이 없습니다 (실행 명령이 있어야 에이전트가 바로 실행)")
    if "(사용할 인자)" in body or "(한 단락:" in body or "(입력 → 처리" in body:
        warns.append("템플릿 자리 표시 문구가 남아 있습니다")
    caps = len(re.findall(r"\b(MUST|ALWAYS|NEVER)\b", body))
    if caps >= 3:
        warns.append(f"대문자 강조(MUST/ALWAYS/NEVER)가 {caps}회입니다. 이유를 설명하는 쪽이 더 잘 따릅니다")
    for ref in re.findall(r"`((?:references|assets|scripts)/[^`\s]+)`", body):
        if not os.path.exists(os.path.join(path, ref.rstrip("/"))):
            warns.append(f"본문이 가리키는 `{ref}`가 없습니다")
    sdir = os.path.join(path, "scripts")
    if os.path.isdir(sdir):
        for fn in sorted(os.listdir(sdir)):
            fp = os.path.join(sdir, fn)
            if fn.endswith((".py", ".sh")) and not os.access(fp, os.X_OK):
                warns.append(f"scripts/{fn}에 실행 권한이 없습니다")
    print("=== skill-creator 점검 ===")
    print("스킬 폴더:", path)
    for e in errs:
        print("ERR :", e)
    for w in warns:
        print("WARN:", w)
    if not errs and not warns:
        print("문제 없음")
    print(f"판정: {'FAIL' if errs else 'PASS'} (ERR {len(errs)}, WARN {len(warns)})")
    print("=== 끝 ===")
    sys.exit(1 if errs else 0)


def snapshot_skill(path: str) -> None:
    """개선 전 이전 버전을 <스킬>-workspace/skill-snapshot/ 에 복사(비교용)."""
    path = os.path.abspath(path)
    if not os.path.isfile(os.path.join(path, "SKILL.md")):
        fail(f"스킬 폴더가 아닙니다: {path}")
    dest = os.path.join(os.path.dirname(path), os.path.basename(path) + "-workspace", "skill-snapshot")
    if os.path.exists(dest):
        shutil.rmtree(dest)
    shutil.copytree(path, dest)
    print("=== skill-creator 스냅샷 ===")
    print("원본:", path)
    print("보관:", dest)
    print("=== 끝 ===")


def create_skill(args) -> None:
    validate_name(args.name)
    validate_description(args.description)
    if args.script:
        validate_script_name(args.script)
    base = os.path.join(args.out, args.name)
    if os.path.exists(base) and not args.overwrite:
        fail(f"'{base}'이(가) 이미 있습니다. 덮어쓰려면 --overwrite를 쓰세요")

    created = []
    os.makedirs(base, exist_ok=True)
    extra = (EXTRA_REFS if args.refs else "") + (EXTRA_ASSETS if args.assets else "")
    skill_md_path = os.path.join(base, "SKILL.md")
    with open(skill_md_path, "w", encoding="utf-8") as f:
        f.write(SKILL_MD.format(
            name=args.name, description=args.description.strip(),
            title=args.name.replace("-", " ").title(),
            script=args.script or "<스크립트이름>.py", extra=extra))
    created.append(skill_md_path)

    if args.script:
        os.makedirs(os.path.join(base, "scripts"), exist_ok=True)
        sp = os.path.join(base, "scripts", args.script)
        with open(sp, "w", encoding="utf-8") as f:
            f.write(SCRIPT_SKELETON.format(
                script_stem=os.path.splitext(args.script)[0],
                description=args.description.strip()))
        os.chmod(sp, 0o755)
        created.append(sp)
    for flag, d in ((args.refs, "references"), (args.assets, "assets")):
        if flag:
            os.makedirs(os.path.join(base, d), exist_ok=True)
            created.append(os.path.join(base, d) + "/")
    if args.evals:
        os.makedirs(os.path.join(base, "evals"), exist_ok=True)
        ep = os.path.join(base, "evals", "evals.json")
        with open(ep, "w", encoding="utf-8") as f:
            json.dump(dict(EVALS, skill_name=args.name), f, ensure_ascii=False, indent=2)
        created.append(ep)

    with open(skill_md_path, encoding="utf-8") as f:
        head = f.read()
    if not head.startswith("---\nname: ") or "description: " not in head.split("---")[1]:
        fail("생성된 SKILL.md의 프론트매터 검증을 통과하지 못했습니다")

    print("=== skill-creator 결과 ===")
    print("스킬 폴더:", base)
    for p in created:
        print("생성:", p)
    print("다음 단계: 자리 표시 문구를 채우고, 아래로 점검 → 실제 요청 2~3개로 시험 → 개선 반복")
    if args.script:
        print(f"python3 {os.path.join(base, 'scripts', args.script)} --help")
    print(f"python3 {os.path.abspath(__file__)} --check {base}")
    print("=== 끝 ===")


def main() -> None:
    ap = argparse.ArgumentParser(description="Aerogravity 스킬 골격 생성·점검 도구")
    ap.add_argument("--name", help="스킬 이름(폴더명, 소문자·숫자·하이픈)")
    ap.add_argument("--description", help="무엇을 하는지 + 언제 쓰는지(트리거 요청 예 포함)")
    ap.add_argument("--script", help="생성할 스크립트 파일명 (예: my_skill.py)")
    ap.add_argument("--out", default=DEFAULT_OUT, help="스킬을 만들 상위 폴더")
    ap.add_argument("--overwrite", action="store_true", help="기존 스킬 폴더 덮어쓰기")
    ap.add_argument("--refs", action="store_true", help="references/ 폴더 생성")
    ap.add_argument("--assets", action="store_true", help="assets/ 폴더 생성")
    ap.add_argument("--evals", action="store_true", help="evals/evals.json 시험 요청 틀 생성")
    ap.add_argument("--check", metavar="DIR", help="기존 스킬 폴더 점검")
    ap.add_argument("--snapshot", metavar="DIR", help="개선 전 스킬 스냅샷 보관")
    args = ap.parse_args()

    if args.check:
        check_skill(args.check)
    elif args.snapshot:
        snapshot_skill(args.snapshot)
    else:
        if not args.name or not args.description:
            fail("생성에는 --name 과 --description 이 필요합니다 (점검은 --check <폴더>)")
        create_skill(args)


if __name__ == "__main__":
    main()
