# `skills-skills` Project Handoff Brief

> 이전 대화(`dartwork.io` 블로그 작성 및 설계 리뷰)에서 확정된 모든 결정과 보완 사항을 손실 없이 인계하기 위한 초기 브리프다.
> `arch-handbook(init)` 및 `arch-design(spec)` 작성의 입력 정본으로 사용하고, Handbook과 spec으로 흡수된 뒤 정리한다.

## 1. 프로젝트 정체성 및 이름 (확정)

- **GitHub 저장소**: `dartworklabs/skills-skills` (Public, `Apache-2.0`)
- **로컬 경로**: `/Users/lsw91/Workspace/skills-skills`
- **단일 라우팅 스킬 이름**: `skills-engineering` (`skills/skills-engineering/SKILL.md`) — 이름 변경하지 않는다 (현재 `skm catalog` 17개 묶음과 충돌 없음 확인 완료).
- **`skm` 카탈로그 논리 이름**: `skills` (초안 완성·도그푸딩 완료 후 별도 단계로 `skills-skm/catalog.toml` 및 `bundle-skills.toml` 등록).
- **스킬 본문 언어**: 영문 정본 (외부 공개 + 멀티 모델 토큰 효율). `README.md`에는 한국어·영어 블로그 링크를 모두 수록한다.
- **내부 개발 환경**: 이 저장소 자체는 `skm`으로 `architecting`, `coding`, `writing` 묶음을 켜고 정석대로 설계·구현·집필하며, 마지막에 완성된 `skills-engineering`으로 자기 자신을 도그푸딩(`audit` + `validate_skill.py` 경고 0 + 동결 시나리오 검증)해 마무리한다.

## 2. 이론적 정본 (필독 소스)

블로그 글이 이 스킬의 설계 철학 정본이다. Handbook과 spec 작성 전 반드시 읽는다.

- 영문 블로그: `/Users/lsw91/Workspace/dartwork.io/src/content/en/blog/agent-skills-mental-model/index.svx`
- 국문 블로그: `/Users/lsw91/Workspace/dartwork.io/src/content/ko/blog/agent-skills-mental-model/index.svx`
- 내부 `skm` 리포 계약 (호환성 확인용): `/Users/lsw91/Workspace/dartwork.io/.claude/skills/skm-basics/skill-repos.md`
- `skm` 계약 검사기 (역할 경계 참고용): `/Users/lsw91/.local/share/skm/repos/_basics/scripts/verify-skill-repo.py`

## 3. 아키텍처 결정

1. **Anthropic `skill-creator` 코드 복사 0줄**:
   - Anthropic의 `SKILL.md`를 포크해 살붙이는 방식은 upstream 병합 충돌, Claude CLI(`claude -p`) 종속, 블로그 원칙과의 자기모순을 낳으므로 채택하지 않는다.
   - `skills-engineering` 본문은 100% 우리 원칙으로 새로 작성한다.
   - 실제 정량 eval 실행·자동 트리거 최적화는 각 스킬 리포의 하네스 또는 외부 표준 eval 도구에 위임하고, 이 스킬은 **에이전트 중립 정적 구조 검사기 1개 + 평가 가이드/최소 직접 검증 절차**만 담는다.
2. **트리거 전략 (`skill-creator` 눈치 보지 않음)**:
   - `skills-engineering`은 우리가 메인으로 쓸 스킬이며 이름이 다르므로 시스템 충돌 버그가 없다.
   - `description`에서 신규 스킬 생성을 피하지 않고, **생성·개정·감사/리팩토링·분류(triage)·평가 전 주기**를 정면으로 내세워 우선 선택되도록 설계한다.
   - 동시에 다른 스킬/플러그인 이름이나 배제 문구는 `description`에 넣지 않는다 (`skm` 계약 §2-2 준수).
3. **도구 중립성 및 프로젝트 위임**:
   - 스킬 본문은 특정 에이전트(Claude Code, Codex, Cursor 등)나 특정 스킬 매니저(`skm`)에 결합하지 않는다.
   - 저장소/배포/worktree/카탈로그 규칙은 *"프로젝트 가이드(`AGENTS.md`, `CLAUDE.md` 등) 또는 스킬 관리자의 규약을 따른다"*로 위임한다.
   - 외부 제품명(`skill-creator`, `claude plugin eval` 등) 예시는 스킬 본문이 아니라 루트 `README.md`에만 둔다.

## 4. 목표 폴더 구조 (1단계 직접 참조, 자기 완결)

```text
skills-skills/
├── README.md                          # 한·영 블로그 링크, 설치법, validate_skill.py vs 리포 계약 검사기 역할 구분, 외부 eval 도구 예시
├── LICENSE                            # Apache-2.0
├── .github/
│   ├── CODEOWNERS                     # Public 리포 main 자동 배포 보안 (필수 리뷰)
│   └── workflows/                     # 단위 테스트 + validate_skill.py 자기 검증 + 공개 시야/계약 검사 CI
├── docs/                              # Handbook, spec, plan, ADR
├── tests/                             # validate_skill.py 단위 테스트 + 자기 검증 동결 eval 시나리오
└── skills/
    └── skills-engineering/
        ├── SKILL.md                   # 작동 철학 + 모드 분기 표 + 공유 관문 (frontmatter: name, description, license: Apache-2.0)
        ├── LICENSE                    # 단독 설치 시에도 따라가는 라이선스
        ├── references/
        │   ├── create.md              # [신규 설계] 3갈래 분류(기존 라우팅 스킬에 참조 추가 옵션 포함) → 3역할+환경정보 → 초안
        │   ├── evolve.md              # [현장 개정] 구체적 관찰 실패 → 3갈래 분류 → 상위 원칙 우선 진단, 최소 범위 수정 → 동결 시나리오 검증
        │   ├── audit-refactor.md      # [레거시 검수·리팩토링] 6축 진단 루브릭 → 범위 승인 → 3단계 변경 분류 리팩토링 → 회귀 확인
        │   ├── prose-standards.md     # [공통 지시문 산문 기준] 긍정 기준+과적용 경계, 닫힌 예외, 탈출구 닫기, 4질문
        │   └── eval-guide.md          # [평가·위임] 3단계 게이트, 시나리오 선동결, none/base/new, near-miss, 도구 없을 때 최소 직접 절차
        └── scripts/
            └── validate_skill.py      # 에이전트 중립 정적 구조 검사기 (PEP 723, `uv run` 호환, 스킬 폴더 내부 배치 필수)
```

## 5. Claude Fable 5.2 & Codex GPT-6.3 Astra 리뷰에서 채택한 필수 보완 사항

아래 항목은 spec·구현 단계에서 반드시 반영한다.

### A. 라우팅 & 1-hop 규칙
- **1-hop 정의**: "참조 파일 간 링크 금지"가 아니라 **"모든 번들 참조 파일이 `SKILL.md`에서 직접 도달 가능함"**으로 정의한다. `SKILL.md`에서 직접 닿지 않는 파일만 2-hop으로 경고한다.
- **분기표 구조**: 3개 주 모드(`create`, `evolve`, `audit`) + 직접 진입 가능한 `eval` 행으로 구성하고, 각 행에 **"기본 참조"**와 **"조건부 추가 참조 (`prose-standards.md`, `eval-guide.md`)"**를 함께 명시해 모든 참조가 진입점에서 1-hop으로 연결되게 한다.
- **`evolve` vs `audit` 경계**: "구체적으로 관찰된 실패가 있는가"로 가른다. 좁은 수정이 들어갈 자리가 없을 만큼 역할이 엉켜 있으면 사용자 승인을 받아 `audit`으로 승격한다.
- **`create` 분류 결과**: 3갈래 분류(일회성 / 프로젝트 가이드 / 공용 스킬)에 더해 **"기존 라우팅 스킬에 참조 파일 추가"**를 명시적 선택지로 둔다.
- **마이그레이션**: `.cursorrules` 등 상시 규칙 이전은 별도 분기/체크로 다룬다 (상당수는 스킬이 아니라 프로젝트 가이드에 남아야 함).

### B. 공유 안전 관문 (Shared Gates)
- **원본 위치 확인 관문 (필수)**: 수정·리팩토링 착수 전 대상 경로가 심링크, 스킬 매니저 전용 clone, 배포 사본인지 반드시 확인한다. 그렇다면 직접 수정하지 않고 원본 저장소(또는 개발 worktree)에서 작업한다.
- **대상 스킬 언어 보존**: `skills-engineering`은 영문 정본이지만, 한국어 등 다른 언어로 쓰인 기존 스킬을 수정·리팩토링할 때 대상 스킬의 언어를 임의로 번역하지 않고 유지한다.
- **비대화 실행 안전장치**: 승인자가 없는 비대화/자동 실행에서는 리팩토링·정책 변경을 적용하지 않고 진단 보고서에서 멈춘다.

### C. 레거시 검수 & 리팩토링 (`audit-refactor.md`)
- **변경의 3단계 분류** (기존 2분류에서 보강):
  1. *같은 파일 내 재배치*
  2. *로드 경로 변경* (참조 파일로 이동, 분할, 병합, 중복 제거) → 로드 확률이 바뀌므로 동결 시나리오로 회귀 확인 필수
  3. *정책·범위 변경* (상시 규칙→선택 발동 스킬 이전, `description`·이름 변경, 관문 제거) → 소유자 명시 승인 필수
- **6축 진단 루브릭 필수 포함 항목**:
  1. 구조·계약 (`validate_skill.py` 자동 검사)
  2. 역할 혼합 & 환경정보/프로젝트 고유 설정 유출
  3. 진입점·라우팅 비대화 + 라이브러리 단위 축(설명 겹침, 목록 예산)
  4. 문장 결함(굿하트 수치 제약, 과도한 부정 금지, 탈출구, How 과고정, 스크립트화 가능한 기계적 검사)
  5. 군살 / 모델 역량 중복 (4질문은 읽어서 확정하지 않고 *"삭제 후보, 무스킬(`none`) 기준선 실행 필요"*로만 표기; 사고 유래 규칙은 git 이력·ADR 확인 후 판단)
  6. 발동 경계 (`description` 품질 및 외부 참조 조사)
- **안전 규칙**:
  - 기존 배포 이름 유지가 기본; 이름 변경·분할·병합 전 들어오는 참조(같은 리포, 카탈로그, 프로젝트 가이드)를 먼저 조사한다. 병합 시 살아남는 이름을 유지하고 양쪽 트리거를 probe한다.
  - 기존 `evals/`와 채점 기준은 산문 개정과 같은 변경에서 고치지 않으며, 변경이 필요하면 별도 승인받는다.
  - 소유하지 않은 외부/설치 전용 스킬은 보고서만 작성하고 수정하지 않는다.

### D. 평가 가이드 & 탈출구 닫기 (`eval-guide.md`)
- **시나리오 선동결은 `create`·`evolve`·`audit` 모두에 적용**: 행동을 바꾸는 수정이라면 편집 전에 재현 입력과 채점 기준을 고정한다. 신규 생성은 `base`가 없으므로 `none` vs `new`로 비교한다.
- **위임 탈출구 닫기**: 리포 하네스나 외부 eval 도구가 없을 때 직접 수행할 최소 절차(동결 시나리오로 `none`/`base` vs `new` 1회 비교)를 본문에 명시한다. 그것도 실행할 수 없으면 **"미실행 + 사유"**를 보고서에 적게 한다.
- **보고서 필수 항목**: 실행한 단계, 건너뛴 단계와 이유, 채점자, blind 여부. 구조 검사 통과를 행동 검증 통과로 보고하는 것을 금지한다.

### E. 정적 구조 검사기 (`skills/skills-engineering/scripts/validate_skill.py`)
- **배치 & 실행 계약**: 스킬 폴더 내부에 위치, 대상 경로를 인자로 받음, 자기 폴더에 파일 쓰기 금지. 종료 코드 구분 (`0` 통과, `1` 오류, `2` 실행 불가/인자·환경 오류).
- **Errors**: frontmatter 누락·문법 오류, `name` 스펙 위반(최대 64자, 소문자·숫자·하이픈) 또는 폴더명 불일치, `description` 누락·비어 있음·1,024자 초과, 깨진 상대 링크(대소문자 엄격 비교), 스킬 폴더 밖 참조(`../`, 심링크 탈출), 비밀정보 패턴(진단 출력에 매치 원문 노출 금지).
- **Warnings**:
  - `SKILL.md`에서 직접 닿지 않는 2-hop 참조 (이미 `SKILL.md`가 가리키는 파일 간 보조 링크는 허용).
  - 고아(orphan) 참조 파일: `references/*.md`로 한정 (`evals/`, `assets/`, `LICENSE`, 스크립트 제외; 디렉토리 참조는 하위 포함). 백틱 경로는 도달 판정에만 쓰고 미존재 오류로 잡지 않음.
  - 블록 스칼라(`|`, `>`) `description` 경고 (`skm` 계약 검사기와의 엇갈림 예방).
  - 에이전트 전용 도구명/경로 하드코딩: 일반 영단어 오탐 방지를 위해 코드 스팬(`` `Read` ``), `"Read tool"` 패턴, 고유 식별자(`TodoWrite`, `mcp__`, `~/.claude/`, `.claude/skills/`, `.cursor/skills/`, `${CLAUDE_PLUGIN_ROOT}`)로 한정. 전제/환경 블록 및 규칙 ID·사유가 달린 억제 주석(나쁜 예 인용용)은 제외.
  - 과도한 `SKILL.md` 분량 경고 (단, 고정 줄 수 합격선이 아니라 점진적 공개 검토 신호로 안내).
- **역할 경계**: `validate_skill.py`는 단일 스킬 폴더의 스펙·이식성, `skm`의 `verify-skill-repo.py`는 리포·카탈로그 계약을 담당한다.

### F. 자기모순(Meta-irony) 방지 & 자기 검증
- "~120줄", "시나리오 2~3개", "3역할 모두 채우기", "루브릭 점수" 같은 대리 지표를 합격 조건으로 쓰지 않는다. 행동 기준(*"건드리는 행동마다 시나리오 1개, `description` 변경 시 near-miss 추가"*, *"축마다 발견 없음 허용, 발견 시 파일·줄 근거 필수"*)으로 작성한다.
- 닫힌 예외 목록(핵심 불변 조건)과 4질문(역량 보강 규칙)의 적용 범위를 한정한다.
- **선동결 자기 검증 시나리오 (`tests/evals/`)**: `SKILL.md` 산문을 쓰기 전에 다음을 먼저 커밋한다:
  - `create` / `evolve` / `audit` 시나리오
  - **"스킬을 만들지 않는 것이 정답인 요청"** (일회성 작업 교정, 프로젝트 고유 `AGENTS.md` 규칙)
  - 발동하면 안 되는 near-miss (`AGENTS.md` 작성, 일반어 "코딩 스킬 부족", 설치/링크 문제)
  - 한국어 프롬프트 시나리오
- **공개 리포 배포 보안**: Public 리포지만 `main`이 내부 `skm` 자동 배포 대상이므로 `CODEOWNERS` + `main` 브랜치 보호를 설정하고, 공개 시야에서 내부 비공개 이름이 누출되지 않도록 검증한다.

## 6. 5단계 실행 로드맵

1. **Handbook & Spec (`arch-handbook(init)` → `arch-design(spec)` → `arch-design(plan)`)**
   - 경량 Handbook 초기화, `skills-engineering` + `validate_skill.py` spec 및 시공 plan 확정.
2. **시나리오 선동결 + `validate_skill.py` 구현 & 테스트 (`code-implement`, `code-testing`, `code-ci`)**
   - `tests/evals/` 자기 검증 시나리오 먼저 커밋.
   - `skills/skills-engineering/scripts/validate_skill.py` 구현, 단위 테스트, GitHub Actions CI, `CODEOWNERS` 설정.
3. **스킬 본문 & README 집필 (`writing-prose`)**
   - `SKILL.md` + `references/` 5개(영문 정본) + 한·영 블로그 연계 `README.md`.
4. **도그푸딩 (`skills-engineering` 자기 적용)**
   - 완성된 `skills-engineering`을 자기 자신에게 적용해 `audit` 수행, `validate_skill.py` 억제되지 않은 경고 0 달성, 동결 시나리오 검증.
5. **Public 배포 & `skm` 카탈로그 등록**
   - `dartworklabs/skills-skills` Public 리포 push, `main` 브랜치 보호 설정, `skills-skm/catalog.toml` 및 `bundle-skills.toml` 등록(카탈로그 논리 이름 `skills`).
