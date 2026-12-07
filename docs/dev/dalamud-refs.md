# 빌드에 필요한 Dalamud 참조

원본 csproj가 `DALAMUD_HOME` 아래에서 어셈블리 여섯을 찾는다. 그것을 어떻게 마련하는지 적는다. CI는 2026-12-07에 걷어냈고(D-23) 지금은 로컬 빌드뿐이다.

## 여섯 중 둘만 한국 클라이언트 전용이다

| 파일 | 출처 | 라이선스 |
|------|------|----------|
| `Dalamud.dll` | 한국 클라이언트 빌드. [MiqoKR/kr-dalamud-updater](https://github.com/MiqoKR/kr-dalamud-updater)가 만든다 | AGPL-3.0 |
| `FFXIVClientStructs.dll` | 공식과 **같은 7.57.0.9378**인데 한국 클라이언트 오프셋과 시그니처가 덧씌워져 바이트가 다르다 | MIT |
| `Lumina.dll` | 공식 배포본과 **바이트가 같다** | |
| `Lumina.Excel.dll` | 공식 배포본과 바이트가 같다 | |
| `InteropGenerator.Runtime.dll` | 공식 배포본과 바이트가 같다 | |
| `ImGuiScene.dll` | 공식 배포본과 바이트가 같다 | |

**뒤의 넷도 공식에서 직접 받지 않는다.** 여섯을 다 이 저장소의 참조 릴리스에서 받는다.

까닭은 공식 쪽에 **버전을 고정한 주소가 없어서**다. `dalamud-distrib` 최상위에 <https://goatcorp.github.io/dalamud-distrib/latest.zip> 하나뿐이고 `api15/`에도 `latest.zip`과 `version`뿐이다. 그 주소는 언제나 최신을 가리키므로, 공식이 버전을 올리는 날 넷의 바이트가 바뀌어 못 박아 둔 해시와 어긋난다. 그러면 **우리 코드가 아닌 이유로 모든 푸시와 모든 PR과 매일의 동기화가 통째로 빨개진다** — 2026-09-10 빌드 실패 여섯 건이 전부 그것이었다.

**"바이트가 같다"는 여전히 재는데, 재는 자리가 다르다.** 참조 릴리스를 만들 때 사람이 한 번 대조하고 결과를 아래에 적는다. 빌드마다 재지 않는다.

**"바이트가 같다"는 것을 2026-09-04에 실제로 쟀다.** 공식 zip을 받아 한국 클라이언트 설치본의 같은 파일과 해시를 대조했고 넷 다 일치했다. 물려받은 주장을 그대로 옮긴 것이 아니다.

**2026-09-20에 15.0.3.5로 다시 쟀고 넷이 또 일치했다.** 그날 공식 `latest.zip`도 15.0.3.5라 같은 어셈블리 버전끼리 잰 것이다. 한국 전용 둘은 예상대로 갈렸고, 그 두 해시가 설치본의 `Dalamud.KR.Compatibility.Patch.json`이 적은 `OfficialClientStructsSha256`·`CompatibleClientStructsSha256`과 각각 맞아떨어진다 — 대조가 우리 계산만으로 닫히지 않는다.

**2026-10-18에 15.0.3.7로 다시 쟀고 넷이 또 일치했다.** 이번에는 공식 `latest.zip`이 이미 15.0.3.8로 앞서 있어서, 공식 15.0.3.7 zip을 **내용 해시로 받았다.** 한국판 업데이터 0.5.5의 검증 기록([`MiqoKR/kr-dalamud-updater`의 `docs/DALAMUD_UPDATER_0.5.5_KR.md`](https://github.com/MiqoKR/kr-dalamud-updater/blob/updater-v0.5.5/docs/DALAMUD_UPDATER_0.5.5_KR.md))이 적은 Hook ZIP SHA-256을 kamori에 넣으면 된다. 받은 파일의 해시가 그 값과 같았다.

    https://kamori.goats.dev/File/Get/82d3efad4615d4b40fdabd458132473d6b69e341cd700293a6bb3ff2b5b77547

**해시는 소문자로 넣는다.** 문서에 적힌 대문자 그대로 넣으면 404다. 한국 전용 둘은 이번에도 설치본 호환 패치 파일(패치 버전 9)의 `OfficialClientStructsSha256`(`A47750CE…`)·`CompatibleClientStructsSha256`(`717FEEEE…`)과 각각 맞는다.

**이 설치본은 업데이터의 [업데이트 확인]으로 깐 것이 아니다.** 업데이터는 kamori의 최신 하나만 받는데 그것이 15.0.3.8이었고, 15.0.3.8의 `FFXIVClientStructs.dll`(`98795452…`)은 업데이터가 아는 공식 해시가 아니라서 패치 단계에서 "검증되지 않은 FFXIVClientStructs 버전"으로 거부된다. 그래서 위 zip을 `Hooks\15.0.3.7`에 풀고 `version.json`을 적은 뒤 업데이터 자신의 `Dalamud.Updater.Gui.exe --patch-hook <폴더>`로 씌웠다. 업데이터가 설치 때 하는 일 가운데 이 경로가 빠뜨리는 것은 서명 캐시 이전 하나다(`Program.cs`의 `InstallHookAsync`). 달라무드가 다시 만든다.

**같은 버전끼리일 때만 성립한다.** 2026-09-09에 공식 `latest.zip`이 15.0.3.3으로 오른 뒤 설치본(아직 15.0.3.2)과 재니 **넷이 다 달라졌다.** 그런데 설치본을 15.0.3.3으로 올린 뒤 다시 재니 **넷이 다시 다 같았다.** 버전 차이였을 뿐 한국 패치와는 무관하다. 대조는 반드시 **같은 어셈블리 버전끼리** 해야 하고, 어긋난 채로 재면 "달라졌으니 표를 고쳐야 한다"는 잘못된 결론에 이른다.

**7.51 다운그레이드는 끝났다.** 한국판 업데이터 0.5.1부터 `FFXIVClientStructs`를 옛 버전으로 갈아 끼우지 않고 공식이 싣는 버전을 그 자리에서 패치한다. 그래서 이 저장소의 `graft` 덧대기 넷이 필요 없어졌다(`decisions.md`의 D-12 해제). 판정 근거는 설치본의 `Dalamud.KR.Compatibility.Patch.json`이고, 거기서 `OfficialClientStructsFileVersion`과 `CompatibleClientStructsFileVersion`이 같은 값이면 다운그레이드가 없다는 뜻이다.

공식 배포가 무엇인지는 이 주소가 말한다. `downloadUrl`이 곧 파일의 sha256이라 받은 것이 그것인지 따로 물을 필요가 없다.

    https://kamori.goats.dev/Dalamud/Release/VersionInfo?track=release

## 재배포하지 않는다

이 여섯은 **빌드할 때 링크만 하는 참조**다. 릴리스 산출물에는 들어가지 않고, 실행할 때는 사용자 자신의 한국 클라이언트 Dalamud 설치본이 준다.

이 프로젝트는 Dalamud와 같은 AGPL-3.0이다. Dalamud의 대응 소스는 위 저장소의 같은 태그에 있다.

## 로컬

`DALAMUD_HOME`이 이미 한국 런처의 Hooks 디렉토리를 가리키고 있다면 그대로 빌드된다. 확인은 이 한 줄로 한다.

    ls "$DALAMUD_HOME"

여섯이 다 있으면 `dotnet build -c Release`가 그대로 된다.

**Debug로 빌드하지 않는다.** 원본 csproj의 `DeployToDevFolder` 타깃이 Debug 조건이라, Debug 빌드는 결과를 개발용 플러그인 자리로 자동 복사한다. 정식 자리와 상호 배타적이라 같이 있으면 같은 모드가 두 번 적재되고, 더 나쁘게는 들리는 것과 낸 것이 갈린 채로 귀 판정을 요청하게 된다.

## 참조 릴리스 (CI용이었다)

**CI를 걷어내 이 릴리스를 받는 쪽이 없다**(D-23, 2026-12-07). 새 어셈블리 버전에서 더 만들 필요는 없다. 이미 올린 것은 그대로 두고, 아래 `--prerelease` 규칙은 한 벌 릴리스에도 걸리므로 남긴다. 아래는 CI가 있을 때의 기록이다.

러너에는 한국 클라이언트가 없고 공식에는 버전을 고정한 주소가 없으므로, **여섯을 다 어딘가에서 받아야 한다.** 이 저장소의 별도 릴리스에 올려 두었고 워크플로가 거기서 받는다.

<https://github.com/dnz3d4c/FF14-a11y-kr/releases/tag/dalamud-kr-15.0.3.7>

- 태그는 어셈블리 버전을 그대로 쓴다.
- 자산은 `.dll` **여섯**과 `SHA256SUMS.txt`, 그리고 출처와 라이선스를 적은 `README.txt`다.
- **`SHA256SUMS.txt`는 여섯 전부를 담는다.** 워크플로는 이것으로 여섯이 다 왔는지와 바이트가 온전한지를 잰다 — 받아 오기가 반만 돼도 `gh`는 0으로 끝난다. 실제로 이 릴리스는 자산 넷이 빠진 채 올라가 있었고, 되받아 재지 않아서 만든 날부터 몰랐다.

**어셈블리 버전이 오르면 릴리스를 새로 만든다.** 같은 태그에 자산을 갈아 끼우지 않는다 — 지난 버전으로 되돌려 빌드해 볼 수 없게 된다. 만들 때 이 순서를 밟는다.

1. 한국 클라이언트 설치본의 Hooks 디렉토리에서 여섯을 꺼낸다.
2. **공식 `latest.zip`을 받아 넷의 해시를 대조한다.** 공식이 그 어셈블리 버전일 때 재야 한다 — 버전이 어긋난 채로 재면 위 문단이 적은 잘못된 결론에 이른다. 결과를 위 표 아래에 날짜와 함께 적는다.
3. 여섯의 `sha256sum`을 `SHA256SUMS.txt`로 적는다. **넷을 빼면 안 된다** — 빌드가 공식에서 아무것도 안 받으므로, 여기 빠진 것은 아무 데서도 안 재진다.
4. `--prerelease`로 발행한다.
5. **되받아 여섯이 다 올라갔는지 잰다.** 2번을 건너뛰거나 3번에서 넷을 빼면 다음 버전에서 폭탄이 다시 장전된다.

**참조 릴리스는 반드시 `--prerelease`로 만든다.** 이것을 빠뜨리면 깃허브가 그 릴리스를 `latest`로 치고, 그 순간 **받는 사람이 여는 주소가 통째로 404가 된다.**

    https://github.com/dnz3d4c/FF14-a11y-kr/releases/latest/download/repo.json
    https://github.com/dnz3d4c/FF14-a11y-kr/releases/latest/download/FF14AccessibilityInstaller-KR.exe

달라무드가 저장소를 조회하는 자리와 사람이 설치 파일을 받는 자리가 둘 다 저 꼴이다. 참조 릴리스에는 그런 이름의 자산이 없으므로 **오류가 아니라 침묵으로** 끊긴다 — 우리 쪽에서는 아무 신호도 안 난다.

2026-09-04에 실제로 그 상태였다. `dalamud-kr-15.0.3.2`가 `latest`였고 두 주소가 404였으며, `v5.95.0.0`을 내면서 발행 시각이 더 나중이라 저절로 풀렸다. **저절로 풀린 것은 고쳐진 것이 아니다** — 다음 참조 릴리스가 올라가는 순간 도로 뺏긴다. 그래서 그 릴리스를 prerelease로 돌려 두었고, 앞으로 만드는 것도 그렇게 한다.

우리 버전을 고르는 쪽은 이미 면역이다. `release_manifest.latest_release_tag`가 `v` 네 마디 태그만 이전 버전으로 본다. 하지만 **깃허브의 `latest`는 우리가 정하는 값이 아니라서 그 검사로는 못 막는다.**

**버전 상수를 한 곳에만 둔다.** 기존 저장소는 워크플로 둘에 같은 값을 두 벌로 갖고 있었고, 갈리는 것을 막는 장치가 "테스트가 YAML을 grep한다"뿐이었다.

## 사용자에게 주는 한 벌은 따로다

참조 릴리스는 빌드용 어셈블리 여섯뿐이다. 설치 프로그램이 사용자 프로필에 넣는 것은 `dalamud-kr-full-<버전>` 한 벌이고, 업데이터가 공식 최신을 못 다루는 동안만 쓴다(`decisions.md`의 D-21).

배치는 업데이터가 프로필에 남기는 것과 같다.

- `addon/Hooks/<버전>/` — 위 절차로 패치한 후크. **`.pdb`와 `cachedSigs`는 뺀다.** `hashes.json`에 pdb 항목이 없고, 시그니처 캐시는 게임이 다시 만든다.
- `dalamudAssets/<자산 번호>/` — 공식 자산 꾸러미. 주소는 `https://kamori.goats.dev/Dalamud/Asset/Meta`의 `packageUrl`이다. 업데이터도 이것을 받아 같은 자리에 푼다.
- `dalamudAssets/asset.ver` — 자산 번호만, 줄바꿈 없이.
- `dalamudAssets/local/` — 빈 폴더.

**올리기 전에 버리는 폴더에 풀어 `--patch-hook`을 한 번 더 돌린다.** pdb를 뺀 상태로도 참조가 다 풀리는지가 거기서 갈린다. 올린 뒤에는 되받아 `SHA256SUMS.txt`로 재고, 압축의 해시를 `kr/Installer/KrDalamudBundle.cs`의 상수에 옮긴다. 참조 릴리스와 같이 `--prerelease`다.
