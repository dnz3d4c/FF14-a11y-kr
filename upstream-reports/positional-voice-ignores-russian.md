# 위치 음성이 러시아어 모드에서 영어 음성을 고른다

**상태**: 초안
**대상**: `FF14Accessibility/Services/PositionalVoiceService.cs`의 `ResolveVoiceName` (v6.08.145)
**심각도**: 중간. 러시아어 모드에서 위치 안내를 음성으로 고른 사용자만 겪는다. 기본값은 꺼짐이다

## 증상

v6.08.145가 더한 위치 음성(적 기준 정면·측면·후방)은 음성을 이렇게 고른다.

    var want = german ? "de" : "en";

`german`에는 `Loc.IsGerman`이 들어온다(`Speak`가 `ApplySettings(Loc.IsGerman)`을 부른다). 그래서 독일어가 아니면 언제나 영어 음성을 찾는다.

러시아어 모드에서는 `PositionalZoneName`이 `L(de, en, ru)`의 러시아어(`Левый фланг` 같은 것)를 돌려준다. **영어 SAPI 음성이 러시아어 문장을 읽게 된다.** 소리는 나지만 알아듣기 어렵다. 소리가 나므로 `Speak`가 `false`를 돌려주지 않고, 스크린 리더로 넘기는 대체 경로도 타지 않는다.

## 같은 원본 안에 이미 맞는 형태가 있다

`WarningVoiceService`는 같은 일을 러시아어까지 따져 한다.

    var want = Loc.IsRussian ? "ru" : Loc.IsGerman ? "de" : "en";

위치 음성 클래스 주석도 "경고 음성을 본떠 지었다"고 적고 있다. 러시아어 분기만 옮겨 오지 않았다.

## 고칠 방향

`ResolveVoiceName`의 영어 칸이 러시아어 모드에서는 러시아어 음성을 찾게 한다. 미리듣기 예문(`PositionalVoiceSampleEn`, `Left flank. Rear.`)도 러시아어 모드에서는 러시아어 구역 이름으로 내야 고른 음성이 실제로 말할 문장을 들려준다.

판정은 소스만으로 난다. 고치기 전에는 러시아어 모드에서 `want`가 `"en"`이고, 고친 뒤에는 `"ru"`다. 러시아어 클라이언트나 러시아어 SAPI 음성 없이 읽어서 확인된다.

## 우리 쪽 사정

한국어판은 덧대기 `positional-voice-culture-code`가 이 줄을 `german ? "de" : Loc.CultureCode`로 바꾼다. `CultureCode`가 `ru`도 알아서 **우리 빌드에서는 러시아어도 같이 맞는다.** 그래도 원본 빌드는 그대로이므로 여기 남긴다. 미리듣기 예문은 우리 덧대기가 한국어 모드만 바꾸므로 러시아어 쪽은 원본이 맡는다.
