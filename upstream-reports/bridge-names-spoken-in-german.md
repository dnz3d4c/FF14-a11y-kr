# 다리 이름이 모든 언어에서 독일어로 발화된다

**상태**: 보고함 — https://github.com/derbruedi/ff14-accessibility/issues/54 (2026-12-08)
**대상**: `FF14Accessibility/Services/MeshBridgeService.cs`의 `Bridges` 표, `AccessibilityStrings.BridgeCrossing` (v6.08.146)
**심각도**: 낮음. 자동 이동이 측정해 둔 끊긴 길을 건널 때만 나온다. 뜻은 안 통해도 안내 자체는 나간다

## 증상

`Bridges` 표의 이름 일곱 개가 독일어 리터럴 하나로만 적혀 있다(87·109·138·162·167·191·196행). `Tor zum Tiefen Wald`, `Steg zu Müßig-Mogry` 같은 것이다.

이 이름은 `BridgeLeg.Name`을 거쳐 `AutoWalkService`의 `_tolk.SpeakInterrupt(AccessibilityStrings.BridgeCrossing(_pendingCrossingName))`(2537행)에서 발화된다. `BridgeCrossing`은 세 언어 문장을 다 갖고 있지만 `{name}`에 독일어를 그대로 끼운다.

- 영어 모드: `There is a gap in the navmesh here; crossing at Steg zu Müßig-Mogry.`
- 러시아어 모드: `… перехожу через Steg zu Müßig-Mogry.`

**한국어판만의 문제가 아니다.** 영어와 러시아어 사용자도 같은 독일어 이름을 듣는다(2026-12-08 사용자 결정: 기존 언어도 영향을 받으면 보고한다).

## 판정

소스만으로 난다. 표의 이름이 `L(...)`을 거치지 않으므로 어느 언어 모드에서도 독일어다. 게임 클라이언트 없이 확인된다.

## 고칠 방향

이름을 언어별로 고르게 한다. 표는 `static readonly`라 타입 초기화 때 한 번 평가되므로, 표를 만들 때 `L(...)`을 부르면 실행 중 언어를 바꿨을 때 안 따라온다. 발화할 때 고르도록 영어·러시아어 이름을 표에 같이 두거나 이름 대신 `AccessibilityStrings`의 키를 두는 쪽이 맞다.

## 우리 쪽 사정

한국어판도 같은 이유로 독일어가 나간다. `tools/ko-speech/golden/speech-sites.json`에 못 고친 결함으로 올려 두었고, `v6.8.146.0` 노트 제한사항에 적었다. 원본이 이름을 언어별로 고르게 하면 대장에 한국어를 더할 자리가 생긴다. 그때 NPC 이름과 지명은 게임 데이터에서 확인한다.
