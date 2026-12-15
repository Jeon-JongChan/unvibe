# unvibe skills

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Agent Skills](https://img.shields.io/badge/Agent_Skills-Cursor_%7C_Claude_Code_%7C_Codex_%7C_Antigravity-1c1917)

[English](README.md) | **한국어** | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

코드베이스의 호출 흐름을 따라 읽을 수 있는 단일 HTML 해설을 만들고, 원한다면 소스 파일의 함수 순서까지 호출 순서에 맞게 재배치하는 Agent Skills 모음입니다.

`unvibe`는 진입점(또는 저장소 전체)에서 정적 호출 관계를 추적해 고정 파일 트리, 단계별 요약, 문장별 툴팁, IDE 스타일 식별자 하이라이팅이 담긴 독립 HTML 한 파일을 생성합니다. 정적 탐색 순서이며 실제 런타임 실행 순서를 보장하지 않습니다.

![unvibe HTML 해설 예시](assets/example-walkthrough.png)

> *생성 결과 예시: 스크롤과 연동되는 좌측 고정 파일 트리, 호출 단계 링크(`→ N`), 출처가 함께 표시되는 문장별 호버/클릭 툴팁, 식별자 더블클릭 하이라이팅(`config`).*

## 스킬 구성

| 스킬 | 역할 |
|-------|--------------|
| [`unvibe`](unvibe/SKILL.md) | 파일 트리, 목차, 단계별 요약, 문장별 설명을 담은 독립 HTML 해설을 생성합니다. |
| [`unvibe-reflow`](unvibe-reflow/SKILL.md) | 동작을 유지한 채 추적한 호출 순서에 맞게 함수 선언을 재배치하고 지정한 HTML의 인용 줄 번호를 갱신합니다. |

두 스킬은 언어와 프레임워크에 중립적이며, 해설 문장은 사용자의 언어로 작성합니다. `unvibe-reflow`는 선언 순서가 동작에 영향을 주거나 안전성을 확인할 수 없는 이동을 자동으로 건너뜁니다. `unvibe-reflow`가 `unvibe`의 추적 결과를 활용할 수 있도록 두 폴더를 나란히 설치하세요.

## 주요 기능

- **단일 독립 HTML**: CDN, 빌드, 로컬 서버 없이 브라우저에서 바로 열 수 있습니다.
- **고정 파일 트리 & 목차**: 스크롤 위치에 맞춰 현재 단계를 트리에 자동 강조하고 섹션 간 빠르게 이동합니다.
- **분기점 단계 색상 구분**: 조건 분기나 예외·대체 경로에 해당하는 단계의 번호, 트리 배지, `→ N` 링크를 주 흐름과 다른 색상으로 구분합니다.
- **라이브러리 · 알고리즘 요약 탭**: 별도 탭에서 추적된 코드에 쓰인 라이브러리 목록과 핵심 알고리즘을 요약해 보여 주며, 단계 번호를 눌러 해당 코드로 바로 이동합니다.
- **문장별 설명**: 마우스 호버, 클릭/탭, 키보드(`Enter`/`Space`, `Esc`)로 각 문장의 입력·결과·이유와 출처(프로젝트 코드/라이브러리)를 확인합니다.
- **식별자 더블클릭 하이라이팅**: 변수나 함수 이름을 더블클릭하면 같은 단계 안에서 해당 식별자가 쓰인 위치를 한눈에 강조합니다.
- **빠른 결정적 렌더러**: 외부 의존성 없는 Python 3.9+ 빌더([`unvibe/scripts/render.py`](unvibe/scripts/render.py))를 포함해 원문 발췌, HTML 이스케이프, 인용·링크·ID 정적 검증을 즉시 처리합니다(Python이 없으면 직접 HTML 작성으로 자동 폴백).
- **안전한 함수 재배치**: 파일 단위로 이동 후 검사를 수행하고, 선언 순서 안전장치와 실패 시 해당 파일만 원복하는 보호 로직을 갖췄습니다.

## 설치

`unvibe`(`page.md`, `tone.md`, `scripts/render.py` 포함)와 `unvibe-reflow` 폴더를 사용하는 에이전트의 스킬 디렉터리에 복사합니다:

| 에이전트 | 프로젝트 경로 | 사용자 경로 |
|---|---|---|
| Cursor | `.agents/skills/` 또는 `.cursor/skills/` | `~/.agents/skills/` 또는 `~/.cursor/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| Antigravity | `.agents/skills/` | `~/.gemini/config/skills/` (레거시: `~/.gemini/antigravity/skills/`) |

기타 IDE는 해당 도구의 Agent Skills 탐색 경로를 확인하세요.

자동 호출을 끄려면:
- **Cursor / Claude Code**: 각 `SKILL.md` frontmatter에 `disable-model-invocation: true` 추가.
- **Codex**: 각 스킬의 `agents/openai.yaml`에 `policy.allow_implicit_invocation: false` 설정.

## 사용법

아래 예시는 셸 명령이 아니라 자연어 프롬프트입니다:

| 요청 | 범위 |
|---------|-------|
| `unvibe <함수명>` | 지정한 함수에서 정상 경로의 프로젝트 내부 호출을 깊이 우선으로 추적합니다. |
| `unvibe start` | 프로그램 진입점에서 정상 경로의 프로젝트 내부 호출을 깊이 우선으로 추적합니다. |
| `unvibe all` | 대체 분기와 예외 경로를 포함한 프로젝트 전체 호출 관계를 추적하고 미확정 동적 호출을 표시합니다. |
| `unvibe-reflow` | 기존 unvibe HTML 또는 호출 추적 목록을 기준으로 함수 선언을 재배치합니다. |

명시적으로 스킬을 호출하려면 Codex에서는 `$unvibe start`, Cursor·Claude Code·Antigravity에서는 `/unvibe start` 형식을 사용합니다(`unvibe-reflow`도 동일).

범위를 지정하지 않으면 `unvibe`는 추적 전에 진입점(`start`)과 전체 코드(`all`) 중 무엇을 볼지 한 번 질문합니다. 기본 진입점이 없고 후보가 여러 개인 경우에도 선택을 요청합니다. `unvibe-reflow`는 HTML을 명시한 경우에만 해당 페이지를 갱신하며, 호출 목록만으로도 실행할 수 있습니다.

출력 파일은 기본으로 `.docs/`(별도 지정 시 해당 경로)에 `YYYY-MM-DD-HHMM-<entry>-flow.html`로 저장됩니다(`<entry>`는 파일명 안전 문자로 정제되며, 충돌 시 `-2`, `-3` 접미사 부여).

### HTML 인터랙션

| 동작 | 결과 |
|---|---|
| 문장에 마우스 올리기 | 출처가 포함된 문장 설명 툴팁 표시 |
| 클릭 / 탭 / `Enter` / `Space` | 해당 문장 툴팁 고정 및 해제 |
| 식별자 더블클릭 | 현재 단계 내 동일 변수·함수명 전체 하이라이팅 |
| `→ N` · 트리/요약 번호 · 호출자 줄에 마우스 올리기 | 대상 단계 코드 또는 호출 원문 미리보기 (`render.py`) |
| 호출자 줄 클릭 | 호출 원문 위치로 스크롤 이동(호출처가 여러 곳이면 선택 목록 표시) (`render.py`) |
| 연결된 함수명 클릭 | 정의 팝오버 표시 및 이동 버튼 제공(`Ctrl`/`Cmd`+클릭 시 바로 이동) (`render.py`) |
| `→ N` 배지 클릭 | 호출 대상 단계로 이동 |
| `Esc` | 고정된 툴팁 닫기 및 식별자 하이라이트 해제 |

## 동작 흐름

```mermaid
flowchart LR
  A[범위 선택] --> B[호출 관계 추적]
  B --> C[HTML 생성<br/>render.py 또는 page.md + tone.md]
  C --> D[문장·인용·링크 확인]
  D -.선택.-> E[unvibe-reflow]
```

## 파일 구성

- `unvibe/SKILL.md`: 범위 선택, 정적 호출 추적, 작성 및 최종 확인 절차
- `unvibe/page.md`: HTML/CSS/JS 계약, 접근성 및 인용 검증 규칙
- `unvibe/tone.md`: 제목·요약·툴팁 문장 규칙
- `unvibe/scripts/render.py`: 외부 의존성 없는 Python 3.9+ HTML 빌더 및 정적 인용·링크 검증기
- `unvibe-reflow/SKILL.md`: 안전한 함수 재배치 및 인용 갱신 절차

## 라이선스

[MIT](LICENSE)
