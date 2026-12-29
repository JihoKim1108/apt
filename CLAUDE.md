# apt

아파트 급지 비교와 갈아타기 계산기. 자세한 내용과 한계 시세 규칙은 `README.md`.

## 작업 규칙

- **시작 전에 허락받기.** 무엇을 어떻게 바꿀지 계획을 먼저 보여주고, 사용자가 허락한 뒤에 파일을 고친다. main에 push하거나 배포하는 일도 계획에 적어 함께 허락받는다. 읽기, 조사, 테스트 실행은 그냥 해도 된다.
- 작업 전에 `git pull`로 최신 상태를 받는다. 여러 세션이 같은 레포를 고친다.
- API 키와 토큰 값은 출력하거나 커밋하지 않는다. 시크릿은 사용자가 직접 등록한다.
- 화면 문장은 쉬운 한국어로 쓴다.
- `apt/index.html`은 빌드 결과다. `src/apt.template.html`을 고치고 다시 빌드한다.
- `apt/data/`의 시세 파일은 자동 수집이 매일 덮어쓴다. 직접 고치는 파일은 `config.json`과 `policy.json`이고, 두 파일의 지역 코드는 같아야 한다.
- 레포 이름을 바꾸면 주소 `/apt/`가 깨진다.
- 홈 카드가 `/apt/data/meta.json`을 읽는다. 위치나 항목 이름을 바꾸면 홈페이지 레포의 `assets/hub.js`도 고친다.

## 레포 네 개

| 레포 | 맡는 것 | 주소 |
|---|---|---|
| `jihokim1108.github.io` | 랜딩페이지, 공통 디자인 원본 | https://jihokim1108.github.io/ |
| `us-market-council` | 미국 증시(AI 투자위원회, 매주) | /us-market-council/ |
| `kr-analyst-weekly` | 한국 증시(주간 보고서, 매주) | /kr-analyst-weekly/ |
| `apt` | 아파트(갈아타기 계산기, 매일) | /apt/ |

서로 다른 프로젝트이고 랜딩페이지가 카드로 모아 보여준다. 공통 이름은 "투자 노트"다.

위쪽 메뉴는 네 레포가 같다: 홈 · 포트폴리오(`/portfolio/`, 비중 자료와 성과·지난 비중 화면은 `kr-analyst-weekly`가 만든다) · 투자 분석(한국, 미국. 첫 화면은 주간 보고서) · 부동산. 메뉴를 바꾸려면 `partials/site-header.html`을 고치고 네 레포에 모두 복사한다.

2026-12-27에 `jihokim1108.github.io`에서 분리했다. 커밋 기록을 다시 만들었으므로 옛 레포의 브랜치는 merge하지 말고 패치로 옮긴다. `build_hub.py`는 여기서 `build_page.py`다.

## 명령

- 빌드: `python scripts/build_page.py`
- 테스트: `python -m pytest -q tests/test_apt_collect.py tests/test_apt_history.py tests/test_apt_places.py`, `node --test tests/apt_calc.test.mjs tests/apt_search.test.mjs`
- 화면 테스트(Playwright 필요): `python -m pytest tests/test_ui.py`

## 배포

**main에 push하면 바로 배포된다**(`pages.yml`). 매일 데이터 수집(`apt-data.yml`)이 끝난 뒤에도 배포된다. 수집에는 시크릿 `DATA_GO_KR_KEY`가 필요하다.

## 공통 디자인 (research-ui v2)

원본은 `jihokim1108.github.io`의 `assets/research-ui/v2/`다. 이 레포의 `apt/vendor/research-ui/v2/`는 복사본이니 직접 고치지 않는다. 원본을 고친 뒤 폴더째 복사하고 `python scripts/check_ui_sync.py`로 확인한다.
