"""배포 검사 테스트.

지키려는 것 셋.

- **어느 저장소에도 안 남은 트리로 만든 물건이 안 나간다.** 원본이 기록된
  커밋에 있고, 우리 소스가 커밋되어 있어야 한다
- **배포물에 이 머신의 것이 섞이지 않는다.** 사용자 이름·홈 경로·설정 파일
- **설치 결과가 Dalamud가 읽는 모양이다.** 어긋나면 오류가 아니라 **침묵**이다.
  버전이 아닌 폴더 이름은 Dalamud가 지우고, 고아 판정을 받으면 적재를 건너뛴다.
  둘 다 게임 안에서는 "모드가 안 뜬다"로만 보인다

여기 있는 것은 규칙 자체다. 산출물을 실제로 재는 것은 `--e2e`가 한다.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

import pack_check
import release_manifest

VERSION = "5.87.0.0"
REPO = Path(__file__).resolve().parents[3]


SPEECH = "System.Speech.dll"
SPEECH_RID = "runtimes/win/lib/net9.0/System.Speech.dll"
SPEECH_CRC = 0xFEED


def zip_crcs(extra: list[str] | None = None) -> dict[str, int]:
    """정상 배포물의 이름과 CRC.

    음성 DLL 둘은 평평 복사가 끝난 뒤라 **내용이 같다.** 그것이 루트에 있는
    것이 윈도 구현이라는 증거다.
    """
    names = [
        "FF14Accessibility.dll",
        "FF14Accessibility.json",
        "FF14Accessibility.deps.json",
        "FF14Accessibility.pdb",
        "NAudio.dll",
        "NAudio.Core.dll",
        "Tolk.dll",
        "nvdaControllerClient64.dll",
        "LICENSE",
        "THIRD-PARTY-NOTICES.md",
    ]
    crcs = {name: 0x1000 + i for i, name in enumerate(names)}
    crcs[SPEECH] = SPEECH_CRC
    crcs[SPEECH_RID] = SPEECH_CRC
    for name in extra or []:
        crcs[name] = 0xDEAD
    return crcs


def manifest(**overrides) -> dict:
    base = {
        "InternalName": "FF14Accessibility",
        "AssemblyVersion": VERSION,
        "DalamudApiLevel": 15,
    }
    base.update(overrides)
    return base


# ── 압축 위생 ──────────────────────────────────────────────────────────────


def test_정상_목록은_통과한다():
    assert pack_check.zip_problems(zip_crcs()) == []


def test_모르는_파일이_섞이면_잡는다():
    problems = pack_check.zip_problems(zip_crcs(["dalamudConfig.json"]))
    assert any("dalamudConfig.json" in p for p in problems)


def test_설정_폴더째_들어가면_잡는다():
    problems = pack_check.zip_problems(zip_crcs(["pluginConfigs/FF14Accessibility.json"]))
    assert any("폴더" in p for p in problems)


def test_힐_모니터_음성이_폴더째_들어가도_지난다():
    """원본 v6.08.5가 mp3 122개를 `assets/partymonitor/`에 담아 배포한다.

    실제 원본 릴리스 압축을 열어 확인했다 - 달라무드가 이 폴더를 그대로
    가져간다. 막으면 배포물을 아예 못 만들고, 통째로 허용하면 화이트리스트가
    뜻을 잃으므로 이름 모양까지 잰다.
    """
    names = [
        "assets/partymonitor/1_-10.mp3",
        "assets/partymonitor/8_35.mp3",
        "assets/partymonitor/dead.mp3",
        "assets/partymonitor/full.mp3",
    ]

    assert pack_check.zip_problems(zip_crcs(names)) == []


def test_그_폴더에_모르는_파일이_섞이면_잡는다():
    """허용이 폴더가 아니라 이름 모양에 걸려 있어야 한다."""
    problems = pack_check.zip_problems(zip_crcs(["assets/partymonitor/readme.txt"]))

    assert any("readme.txt" in p for p in problems)


def test_새_소리_세트가_폴더째_들어가도_지난다():
    """원본 v6.08.145가 효과음 42개를 `assets/sounds/`에 담아 배포한다.

    원본 릴리스 압축(`latest.zip`)을 열어 42개 이름이 우리 압축과 같은 것을
    확인했다(2026-12-07). 힐 모니터 음성과 같이 폴더가 아니라 이름 모양에 건다.
    """
    names = [
        "assets/sounds/aoe_bright.wav",
        "assets/sounds/cue_drop_ahead.wav",
        "assets/sounds/cue_skill_ready.wav",
        "assets/sounds/gauge_healer_1397.wav",
        "assets/sounds/vital_hp.wav",
    ]

    assert pack_check.zip_problems(zip_crcs(names)) == []


def test_소리_폴더에_모르는_파일이_섞이면_잡는다():
    names = [
        "assets/sounds/readme.txt",
        "assets/sounds/Aoe.wav",
        "assets/sounds/sub/cue_bump.wav",
        "assets/sounds/cue_bump.wav.exe",
    ]
    problems = pack_check.zip_problems(zip_crcs(names))

    for name in names:
        assert any(name in p for p in problems), name


def test_dll이_빠지면_잡는다():
    crcs = {n: c for n, c in zip_crcs().items() if n != "FF14Accessibility.dll"}
    assert any("FF14Accessibility.dll" in p for p in pack_check.zip_problems(crcs))


# ── 경고 음성 DLL ──────────────────────────────────────────────────────────
#
# 틀리면 적재도 되고 검사도 통과하고 **첫 전투 경고에서 던진다.** NuGet이
# 같은 이름으로 두 벌을 주는데 루트에 오는 쪽이 윈도 밖에서 던지는 껍데기라,
# csproj의 `FlattenSpeechRuntime`이 진짜를 그 위에 덮는다.


def test_음성_dll이_중립판이면_잡는다():
    crcs = zip_crcs()
    crcs[SPEECH] = SPEECH_CRC ^ 0xFF  # 덮어쓰기가 안 돌아 원본이 그대로 남은 꼴
    assert any(SPEECH in p for p in pack_check.zip_problems(crcs))


def test_음성_dll이_아예_없으면_잡는다():
    crcs = {n: c for n, c in zip_crcs().items() if n != SPEECH}
    assert any(SPEECH in p for p in pack_check.zip_problems(crcs))


def test_runtimes_원본이_없으면_잡는다():
    crcs = {n: c for n, c in zip_crcs().items() if n != SPEECH_RID}
    assert any(SPEECH in p for p in pack_check.zip_problems(crcs))


def test_패키지가_다음_tfm으로_올라가도_통과한다():
    crcs = {n: c for n, c in zip_crcs().items() if n != SPEECH_RID}
    crcs["runtimes/win/lib/net10.0/System.Speech.dll"] = SPEECH_CRC
    assert pack_check.zip_problems(crcs) == []


def test_음성_말고_다른_폴더는_그대로_잡는다():
    problems = pack_check.zip_problems(zip_crcs(["runtimes/win/lib/net9.0/NAudio.dll"]))
    assert any("폴더" in p for p in problems)


def test_개인_흔적을_utf16으로도_찾는다():
    blob = b"\x00\x01" + "tester".encode("utf-16-le")
    assert pack_check.personal_traces(blob, ["tester"]) == ["tester"]


def test_흔적이_없으면_조용하다():
    assert pack_check.personal_traces(b"harmless bytes", ["tester"]) == []


# ── 매니페스트 ─────────────────────────────────────────────────────────────


def test_매니페스트가_빌드와_같으면_통과():
    assert pack_check.manifest_problems(manifest(), VERSION) == []


def test_버전이_어긋나면_잡는다():
    problems = pack_check.manifest_problems(manifest(), "5.88.0.0")
    assert any("버전이 빌드 설정과 다르다" in p for p in problems)


def test_설치_뒤에_붙는_필드가_배포물에_있으면_잡는다():
    problems = pack_check.manifest_problems(manifest(WorkingPluginId="x"), VERSION)
    assert any("WorkingPluginId" in p for p in problems)


# ── 저장소 주소 ────────────────────────────────────────────────────────────


def test_저장소_주소를_두_벌로_안_갖는다():
    """만드는 쪽과 재는 쪽이 **같은 문자열 하나**를 본다.

    두 벌로 들고 있으면 한쪽만 고쳤을 때 검사는 통과하는데 실물이 다른
    상태가 된다. 그 상태에서 Dalamud는 우리 모드를 고아로 보고 적재를
    건너뛴다 - 게임 안에서는 "모드가 안 뜬다"로만 보인다.
    """
    assert pack_check.KR_REPO_URL is release_manifest.REPO_JSON_URL


# ── 설치 모양 ──────────────────────────────────────────────────────────────


def install(tmp_path, version_dir: str = VERSION, *, voices: bool = True, **manifest_overrides):
    root = tmp_path / "installedPlugins" / "FF14Accessibility"
    target = root / version_dir
    target.mkdir(parents=True)
    (target / "FF14Accessibility.dll").write_bytes(b"dll")
    if voices:
        voice_dir = target / "assets" / "partymonitor"
        voice_dir.mkdir(parents=True)
        for name in pack_check.party_monitor_voice_names():
            (voice_dir / name).write_bytes(b"mp3")
    fields = {
        "InternalName": "FF14Accessibility",
        "AssemblyVersion": version_dir,
        "DalamudApiLevel": 15,
        "InstalledFromUrl": pack_check.KR_REPO_URL,
        "Disabled": False,
        "ScheduledForDeletion": False,
        "WorkingPluginId": "3a0abc23-2f5e-4a55-bbd2-f517f16e51db",
    }
    fields.update(manifest_overrides)
    (target / "FF14Accessibility.json").write_text(json.dumps(fields), encoding="utf-8")
    return root


def test_정식_설치_모양은_통과한다(tmp_path):
    assert pack_check.installed_layout_problems(install(tmp_path)) == []


def test_버전이_아닌_폴더_이름을_잡는다(tmp_path):
    # Dalamud의 CleanupPlugins가 이런 폴더를 지운다. 조용히 사라진다.
    root = install(tmp_path, version_dir="latest")
    assert any("버전이 아니다" in p for p in pack_check.installed_layout_problems(root))


def test_고아가_되는_출처를_잡는다(tmp_path):
    root = install(tmp_path, InstalledFromUrl="")
    problems = pack_check.installed_layout_problems(root)
    assert any("고아" in p for p in problems)


def test_저장소를_안_가리키면_잡는다(tmp_path):
    # OFFICIAL은 적재는 되지만 "공식 저장소가 우리를 목록에 갖고 있다"는 주장이고
    # 그건 사실이 아니다. Dalamud가 IsDecommissioned를 세우고, 프로필을 다시
    # 적용할 때(캐릭터 전환) 켜지지 않는다. 설치 프로그램이 저장소를 등록한 뒤
    # 매니페스트를 옮기므로, 끝나고도 OFFICIAL이면 그 단계가 안 돈 것이다.
    root = install(tmp_path, InstalledFromUrl="OFFICIAL")
    assert any("저장소" in p for p in pack_check.installed_layout_problems(root))


def test_설치_프로그램의_씨앗과_같은_컨테이너를_만든다(tmp_path):
    # 검사가 설치 프로그램보다 더 갖춰진 프로필을 만들면, 설치 프로그램이 못
    # 만드는 구조를 검사가 대신 만들어 주는 셈이 된다. 그래서 첫 설치가 반드시
    # 실패하는 결함이 배포 직전까지 안 잡힌 적이 있다.
    root = tmp_path / "profile"
    root.mkdir()
    pack_check._seed_profile(root)

    seeded = json.loads((root / "dalamudConfig.json").read_text(encoding="utf-8"))
    assert set(seeded) - {"$type"} == pack_check.installer_seed_containers(REPO)


def test_버전_폴더가_둘이면_잡는다(tmp_path):
    root = install(tmp_path)
    (root / "5.86.0.0").mkdir()
    assert any("하나여야" in p for p in pack_check.installed_layout_problems(root))


def test_신원이_비면_잡는다(tmp_path):
    root = install(tmp_path, WorkingPluginId="")
    assert any("WorkingPluginId" in p for p in pack_check.installed_layout_problems(root))


def test_힐_모니터가_읽는_이름을_원본과_같은_식으로_만든다():
    # NumberVoiceBank.Load가 여는 이름: 자리 1~8 x 음높이 +35..-35(5 간격), dead, full.
    names = pack_check.party_monitor_voice_names()
    assert len(names) == 122
    assert {"1_35.mp3", "1_0.mp3", "8_-35.mp3", "dead.mp3", "full.mp3"} <= set(names)
    assert all(pack_check.PARTY_MONITOR_MP3.match(f"assets/partymonitor/{n}") for n in names)


def test_힐_모니터_음성_폴더가_통째로_없으면_잡는다(tmp_path):
    # 2026-09-29 실측: 설치 프로그램이 압축의 하위 폴더를 버려서 설치본에
    # assets가 없었고, 힐 모니터는 소리 없이 "불러오는 중"에서 멈췄다.
    root = install(tmp_path, voices=False)
    problems = pack_check.installed_layout_problems(root)
    assert any("partymonitor" in p for p in problems)


def test_빠진_음성_파일을_이름으로_댄다(tmp_path):
    root = install(tmp_path)
    voice_dir = root / VERSION / "assets" / "partymonitor"
    (voice_dir / "3_-15.mp3").unlink()
    (voice_dir / "dead.mp3").unlink()
    problems = pack_check.installed_layout_problems(root)
    joined = "\n".join(problems)
    assert "3_-15.mp3" in joined and "dead.mp3" in joined
    assert "1_0.mp3" not in joined


def test_버전_파싱():
    assert pack_check.parse_version("5.87.0.0") == (5, 87, 0, 0)
    assert pack_check.parse_version("5.87") == (5, 87)
    assert pack_check.parse_version("latest") is None
    assert pack_check.parse_version("5.87.0-rc1") is None


# ── KR 바인딩 ──────────────────────────────────────────────────────────────

ASMREF_FAIL = """\
# plugin: FF14Accessibility.dll
# Dalamud ref=15.0.3.2 actual=15.0.3.2
  (no issues)
# FFXIVClientStructs ref=7.55.1.8875 actual=7.51.0.8667
  MISSING MEMBER  ...RaptureGearsetModule.IsItemRegisteredToGearset    want Boolean ...
SUMMARY: 931 checked, 0 missing-type, 1 missing-member, 0 arity, 0 sig-diff
"""


def test_안_붙는_멤버만_뽑아_말한다():
    # 931건 중 걸린 한 줄이 전문에 묻히면 아무도 안 읽는다.
    detail = pack_check.binding_detail(ASMREF_FAIL)
    assert "IsItemRegisteredToGearset" in detail
    assert "no issues" not in detail


def test_고를_줄이_없으면_원문이라도_보여_준다():
    assert "터졌다" in pack_check.binding_detail("", "도구가 터졌다")
    assert pack_check.binding_detail("", "") == "(출력 없음)"


def test_참조_자리를_DALAMUD_HOME에서_얻는다(tmp_path, monkeypatch):
    """참조가 어디 있는지는 `docs/dev/dalamud-refs.md`가 정한다.

    검사가 그 값을 안 보고 따로 찾으면 빌드한 참조와 대조한 참조가 갈린다.
    """
    monkeypatch.setenv("DALAMUD_HOME", str(tmp_path))
    assert pack_check.kr_dalamud_dir() == tmp_path


# ── Dalamud 준비 완료 판정 ─────────────────────────────────────────────────
#
# **넷 중 셋은 정상 실행에서 안 생긴다.** 마커 없이 폴더만 있는 상태는 업데이터가
# 아직 쓰는 중일 때이고, 2026-08-20에 설치 프로그램이 정확히 그 틈에 끼어들어
# 플러그인을 먼저 깔았다(07:57:41 배치, 에셋은 07:57:46 도착). 조건을 인위로
# 만들지 않으면 한 번도 안 태워지는 휴면 경로다.
#
# 판정을 파이썬으로 옮겨 적지 않고 **실물 EXE에 물어본다.** 옮겨 적으면 그게
# 두 번째 사본이 되고, 사본은 조용히 갈라진다(`installer_seed_containers`가
# 소스에서 씨앗을 읽는 것과 같은 이유다).

INSTALLER_CSPROJ = REPO / "build" / "Installer" / "FF14AccessibilityInstaller.csproj"

#: 설치 프로그램이 자기 안에 품는 런처. csproj가 **발행 결과**를 자원으로
#: 넣으므로 먼저 발행해 두지 않으면 설치 프로그램 빌드가 CS1566으로 죽는다.
LAUNCHER_CSPROJ = REPO / "build" / "Launcher" / "FF14AccessibilityPlay.csproj"


def _dotnet(dotnet: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(dotnet), *args, "-c", "Release", "-v", "quiet", "--nologo"],
        capture_output=True,
        text=True,
        timeout=600,
    )


@pytest.fixture(scope="module")
def installer_exe() -> Path:
    """지금 조립한 트리에서 빌드한 설치 프로그램.

    `dist/`의 것을 안 쓴다 - 그건 **마지막 패킹 시점의 것**이라, 판정을 고친
    직후에 재면 낡은 바이너리를 재고 초록이 거짓말이 된다.
    """
    dotnet = pack_check.dotnet_path()
    if not dotnet.is_file() or not INSTALLER_CSPROJ.is_file():
        pytest.skip("dotnet SDK나 조립한 설치 프로그램 소스가 없다")

    published = _dotnet(dotnet, "publish", str(LAUNCHER_CSPROJ), "-r", "win-x64")
    if published.returncode != 0:
        pytest.fail(f"런처 발행 실패:\n{published.stdout}{published.stderr}")

    built = _dotnet(dotnet, "build", str(INSTALLER_CSPROJ))
    if built.returncode != 0:
        pytest.fail(f"설치 프로그램 빌드 실패:\n{built.stdout}{built.stderr}")

    # `publish\`는 제외한다. 배포용 EXE가 거기 남는데, 그건 방금 빌드한 것이
    # 아니라 **마지막 패킹 시점의 것**이다.
    exes = [
        exe
        for exe in (INSTALLER_CSPROJ.parent / "bin" / "Release").rglob("*-KR.exe")
        if "publish" not in exe.parts
    ]
    if not exes:
        pytest.fail("빌드는 됐는데 EXE를 못 찾았다")
    return max(exes, key=lambda exe: exe.stat().st_mtime)


@pytest.mark.parametrize(
    ("marker", "assets", "ready", "label"),
    [
        (False, False, False, "빈 Hooks 폴더만 - 옛 설치 잔재도 이 모양이다"),
        (False, True, False, "마커 없이 에셋만"),
        (True, False, False, "마커는 왔고 에셋이 아직 없다 - 실제로 겪은 상태"),
        (True, True, True, "둘 다 있다"),
    ],
)
def test_준비_완료_판정(installer_exe, tmp_path, marker, assets, ready, label):
    root = tmp_path / "profile"
    root.mkdir()
    pack_check._seed_dalamud(root, marker=marker, assets=assets)

    done = pack_check.run_check(installer_exe, root)
    assert pack_check.dalamud_ready(done.stdout) is ready, f"{label}\n{done.stdout}"


def test_판정_줄이_없으면_조용히_통과하지_않는다():
    # 라벨이 바뀌면 위 넷이 전부 무의미해진다. 그때 예외로 죽어야 한다.
    with pytest.raises(ValueError):
        pack_check.dalamud_ready("[OK ] profile root  C:\\x")


# ── dalamudConfig ──────────────────────────────────────────────────────────

DEV_DLL = r"C:\p\devPlugins\FF14Accessibility\FF14Accessibility.dll"
ID = "3a0abc23-2f5e-4a55-bbd2-f517f16e51db"


def config(entries: list[dict], locations=None, dev_settings=None, repos=None) -> dict:
    return {
        "DefaultProfile": {"Plugins": {"$values": entries}},
        "DevPluginLoadLocations": {"$values": locations or []},
        "DevPluginSettings": dev_settings or {},
        "ThirdRepoList": {
            "$values": [{"Url": pack_check.KR_REPO_URL, "IsEnabled": True}]
            if repos is None
            else repos
        },
    }


def enabled_entry(**overrides) -> dict:
    entry = {"InternalName": "FF14Accessibility", "WorkingPluginId": ID, "IsEnabled": True}
    entry.update(overrides)
    return entry


def test_정상_설정은_통과한다():
    assert pack_check.config_problems(config([enabled_entry()]), ID, DEV_DLL) == []


def test_저장소가_등록_안_되면_잡는다():
    # 매니페스트가 가리키는 저장소가 설정에 없으면 그게 고아다. 오류 없이 안 뜬다.
    problems = pack_check.config_problems(config([enabled_entry()], repos=[]), ID, DEV_DLL)
    assert any("저장소" in p for p in problems)


def test_등록은_됐는데_꺼져_있으면_잡는다():
    disabled = [{"Url": pack_check.KR_REPO_URL, "IsEnabled": False}]
    problems = pack_check.config_problems(config([enabled_entry()], repos=disabled), ID, DEV_DLL)
    assert any("저장소" in p for p in problems)


def test_꺼져_있으면_잡는다():
    problems = pack_check.config_problems(config([enabled_entry(IsEnabled=False)]), ID, DEV_DLL)
    assert any("꺼져" in p for p in problems)


def test_신원이_갈리면_잡는다():
    entry = enabled_entry(WorkingPluginId="99999999-9999-9999-9999-999999999999")
    problems = pack_check.config_problems(config([entry]), ID, DEV_DLL)
    assert any("WorkingPluginId" in p for p in problems)


def test_dev_적재_경로가_남으면_잡는다():
    cfg = config([enabled_entry()], locations=[{"Path": DEV_DLL, "IsEnabled": True}])
    problems = pack_check.config_problems(cfg, ID, DEV_DLL)
    assert any("두 번 적재" in p for p in problems)


def test_dev_설정_항목이_남으면_잡는다():
    cfg = config([enabled_entry()], dev_settings={DEV_DLL: {"StartOnBoot": True}})
    problems = pack_check.config_problems(cfg, ID, DEV_DLL)
    assert any("DevPluginSettings" in p for p in problems)


def test_항목이_둘이면_잡는다():
    cfg = config([enabled_entry(), enabled_entry()])
    assert any("하나여야" in p for p in pack_check.config_problems(cfg, ID, DEV_DLL))


# ── 받는 폴더에 무엇이 있나 ────────────────────────────────────────────────
#
# 설치를 시작하려면 읽어야 하는 문서를 정작 받는 사람이 못 갖고 있던 적이
# 있다. exe와 zip만 나가고 안내는 저장소에만 있었다.


def make_dist(tmp_path, *, doc=True, keys=True, manifests=True, notes=True):
    """받는 사람에게 그대로 주는 루트 넷 + 기계가 읽는 `release/`."""
    (tmp_path / "FF14Accessibility.zip").write_bytes(b"")
    (tmp_path / release_manifest.INSTALLER_NAME).write_bytes(b"")
    if doc:
        (tmp_path / pack_check.GUIDE_NAME).write_text("안내", encoding="utf-8")
    if keys:
        (tmp_path / pack_check.KEYS_NAME).write_text("목록", encoding="utf-8")

    release = tmp_path / pack_check.RELEASE_DIR_NAME
    release.mkdir(exist_ok=True)
    if manifests:
        for name in pack_check.RELEASE_MANIFESTS:
            (release / name).write_text("{}", encoding="utf-8")
    if notes:
        (release / pack_check.RELEASE_NOTES_NAME).write_text("판", encoding="utf-8")
    return tmp_path


def test_배포_폴더가_아예_없으면_그렇게_말한다(tmp_path):
    """**잴 것이 없는 것을 통과로 세지 않는다.**

    이 저장소에는 `dist`를 만드는 절차가 아직 없어서 지금은 반드시 여기로
    온다. 빈 목록을 돌려주면 검사가 도는 것과 안 도는 것이 같은 얼굴이 된다.
    """
    problems = pack_check.dist_layout_problems(tmp_path / "dist")
    assert problems
    assert any("배포 폴더가 없다" in p for p in problems)


def test_안내_문서가_배포물로_센다(tmp_path):
    """있다고 "배포물이 아닌 것"으로 잡히면 안 된다."""
    problems = pack_check.dist_layout_problems(make_dist(tmp_path))
    assert problems == []


def test_안내_문서가_빠지면_잡는다(tmp_path):
    problems = pack_check.dist_layout_problems(make_dist(tmp_path, doc=False))
    assert any(pack_check.GUIDE_NAME in p for p in problems)


def test_단축키_목록이_빠지면_잡는다(tmp_path):
    """사용 안내 4장에 키가 전량 있으니 없어도 되는 것처럼 보인다.

    그런데 그 4장은 키마다 설명이 붙어 빠르게 훑을 수가 없다. 목록만 필요한
    사람이 받는 것이 이 파일이라 빠지면 그 길이 통째로 없어진다.
    """
    problems = pack_check.dist_layout_problems(make_dist(tmp_path, keys=False))
    assert any(pack_check.KEYS_NAME in p for p in problems), problems


def test_모르는_파일은_여전히_잡는다(tmp_path):
    dist = make_dist(tmp_path)
    (dist / "내_설정.json").write_text("{}", encoding="utf-8")
    problems = pack_check.dist_layout_problems(dist)
    assert any("내_설정.json" in p for p in problems)


def test_릴리스_매니페스트가_빠지면_잡는다(tmp_path):
    """릴리스에 이 둘이 안 올라가면 자기 갱신과 커스텀 저장소가 통째로 죽는다.

    그런데 받는 쪽은 그걸 오류가 아니라 "새 판이 없다"로 읽는다 - 설치
    프로그램은 `installer.json`이 없으면 안내 한 줄만 남기고 넘어간다.
    나갈 자리에 있나를 여기서 못박는다.
    """
    problems = pack_check.dist_layout_problems(make_dist(tmp_path, manifests=False))
    for name in pack_check.RELEASE_MANIFESTS:
        assert any(name in p for p in problems), (name, problems)


def test_릴리스_매니페스트는_배포물로_센다(tmp_path):
    """있다고 "배포물이 아닌 것"으로 잡히면 패킹이 매번 걸린다."""
    assert pack_check.dist_layout_problems(make_dist(tmp_path)) == []


# ── 루트는 사용자 것, release는 기계 것 ────────────────────────────────────
#
# 사용 안내가 "압축을 풀면 그 안에 넷이 들어 있습니다"라고 세어 주는 그 폴더가
# dist 루트다. 거기에 사람이 안 여는 파일이 섞이면 무엇을 눌러야 하는지 헷갈린다.


def test_루트에_기계용_파일이_섞이면_잡는다(tmp_path):
    dist = make_dist(tmp_path)
    (dist / "repo.json").write_text("{}", encoding="utf-8")
    problems = pack_check.dist_layout_problems(dist)
    assert any("repo.json" in p for p in problems)


def test_release_폴더가_있다고_잡지_않는다(tmp_path):
    """하위 폴더를 "배포물이 아닌 것"으로 세면 패킹이 매번 걸린다."""
    assert pack_check.dist_layout_problems(make_dist(tmp_path)) == []


def test_release_폴더가_통째로_없으면_잡는다(tmp_path):
    dist = make_dist(tmp_path)
    shutil.rmtree(dist / pack_check.RELEASE_DIR_NAME)
    problems = pack_check.dist_layout_problems(dist)
    assert any(pack_check.RELEASE_DIR_NAME in p for p in problems)


def test_릴리스_노트는_있어도_되고_없어도_된다(tmp_path):
    """판마다 사람이 쓰는 것이라 여기서 요구하지 않는다.

    패킹은 노트를 쓰기 전에 도니까, 여기서 요구하면 그냥 빌드만 하려던
    사람이 매번 걸린다. 없으면 낼 수 없다는 것은 발행하는 자리가 못박는다.
    """
    assert pack_check.dist_layout_problems(make_dist(tmp_path, notes=False)) == []
    assert pack_check.dist_layout_problems(make_dist(tmp_path, notes=True)) == []


def test_release_폴더에_모르는_것이_있으면_잡는다(tmp_path):
    dist = make_dist(tmp_path)
    (dist / pack_check.RELEASE_DIR_NAME / "메모.txt").write_text("x", encoding="utf-8")
    problems = pack_check.dist_layout_problems(dist)
    assert any("메모.txt" in p for p in problems)


# ---------- 소스 게이트 ----------
#
# 막는 것은 **어느 저장소에도 안 남은 트리로 만든 물건이 나가는 것**이다.
# 커밋 안 된 워킹트리에서 나온 산출물이 발행 직전까지 간 적이 있고, 그 트리는
# 어느 저장소에도 안 남아서 무엇이 나갔는지 되짚을 방법이 없었다.
#
# **우리 기계에서 자연히 발생하지 않는 경로다.** 지금 트리가 깨끗하면 막는
# 쪽을 한 번도 안 타 보고 나갈 수 있으므로, 조건을 인위로 만들어 **막는 쪽과
# 지나는 쪽을 둘 다** 태운다.


def _git(*args, cwd):
    return subprocess.run(
        ["git", "-c", "core.hooksPath=", *args], cwd=cwd, capture_output=True, text=True
    )


def _commit_all(repo, message):
    _git("add", "-A", cwd=repo)
    _git("commit", "-m", message, cwd=repo)


def _init(path):
    path.mkdir(parents=True, exist_ok=True)
    _git("init", "-b", "main", cwd=path)
    _git("config", "user.email", "t@example.invalid", cwd=path)
    _git("config", "user.name", "t", cwd=path)
    return path


@pytest.fixture
def 저장소(tmp_path):
    """원본 서브모듈 하나와 우리 소스를 갖춘 작은 저장소.

    `git submodule add`를 안 쓴다 - 로컬 경로 클론은 git 설정에 매여 있어서
    기계마다 되고 안 되고가 갈린다. 안에 저장소를 만들고 `git add`하면 git이
    그것을 gitlink으로 기록하므로 실물과 같은 모양이 나온다.
    """
    upstream = _init(tmp_path / "upstream")
    (upstream / "a.cs").write_text("원본\n", encoding="utf-8")
    _commit_all(upstream, "원본")

    repo = _init(tmp_path)
    for name in pack_check.SOURCE_DIRS:
        (repo / name).mkdir(exist_ok=True)
        (repo / name / "x.txt").write_text("우리 것\n", encoding="utf-8")
    _commit_all(repo, "첫 커밋")
    return repo


def test_깨끗하면_게이트를_지난다(저장소):
    assert pack_check.source_gate_problems(저장소) == []


def test_생성물은_안_센다(저장소):
    """`build/`는 원본과 우리 소스에서 나오는 것이라 커밋되지 않는다.

    그것까지 세면 게이트가 조립할 때마다 걸려서 아무도 안 쓰게 된다.
    """
    (저장소 / "build").mkdir()
    (저장소 / "build" / "x.dll").write_bytes(b"built")
    assert pack_check.source_gate_problems(저장소) == []


def test_우리_소스에_커밋_안_된_변경이_있으면_막는다(저장소):
    (저장소 / "kr" / "x.txt").write_text("손댄 것\n", encoding="utf-8")
    problems = pack_check.source_gate_problems(저장소)
    assert any("커밋 안 된 변경" in p for p in problems)
    assert any("kr/x.txt" in p for p in problems), problems


def test_추적_안_되는_새_파일도_잡는다(저장소):
    """새 파일이 빌드에 들어가는 것도 같은 사고다.

    나간 물건에는 있는데 저장소에는 없다.
    """
    (저장소 / "replace" / "새것.cs").write_text("class X { }\n", encoding="utf-8")
    assert pack_check.source_gate_problems(저장소)


def test_원본을_손대면_막는다(저장소):
    """`upstream/`은 읽기만 하는 것이 이 저장소의 전제다."""
    (저장소 / "upstream" / "a.cs").write_text("손댄 것\n", encoding="utf-8")
    problems = pack_check.source_gate_problems(저장소)
    assert any("손댄 것이 있다" in p for p in problems)
    assert any("a.cs" in p for p in problems), problems


def test_원본이_기록과_다른_커밋에_있으면_막는다(저장소):
    """조립은 워킹트리를 읽고 저장소는 gitlink을 기록한다.

    둘이 갈리면 나간 물건이 어느 원본 판에서 나왔는지가 안 정해진다.
    """
    upstream = 저장소 / "upstream"
    (upstream / "b.cs").write_text("새 판\n", encoding="utf-8")
    _commit_all(upstream, "원본 새 커밋")

    problems = pack_check.source_gate_problems(저장소)
    assert any("기록과 다른 커밋" in p for p in problems), problems


def test_원본이_안_받아졌으면_그렇게_말한다(저장소):
    """서브모듈을 안 받은 클론이다.

    빈 폴더 안에서 git에 물으면 **부모 저장소가 답한다.** 그것을 그대로
    믿으면 "안 받아졌다"가 "기록과 다르다"로 둔갑해서, 받으면 되는 상황에
    엉뚱한 곳을 뒤지게 된다.
    """
    # 지우지 않고 치운다 - git 개체 파일이 읽기 전용이라 윈도에서 못 지운다.
    # 남는 모양은 같다: 폴더는 있는데 그 자신이 저장소가 아니다.
    (저장소 / "upstream" / ".git").rename(저장소 / "치운것")
    problems = pack_check.source_gate_problems(저장소)
    assert any("안 받아졌다" in p for p in problems), problems


def test_기록이_아예_없으면_막는다(tmp_path):
    """원본을 한 번도 안 기록한 저장소. 나가는 물건의 출처를 못 적는다."""
    repo = _init(tmp_path)
    (repo / "kr").mkdir()
    (repo / "kr" / "x.txt").write_text("우리 것\n", encoding="utf-8")
    _commit_all(repo, "첫 커밋")
    problems = pack_check.source_gate_problems(repo)
    assert any("기록이 없다" in p for p in problems), problems


def test_스테이징한_기록을_먼저_읽는다(저장소):
    """`git add upstream`을 막 마친 커밋 직전 상태.

    HEAD를 먼저 보면 방금 옮긴 기록을 어긋났다고 잡는다.
    """
    upstream = 저장소 / "upstream"
    (upstream / "b.cs").write_text("새 판\n", encoding="utf-8")
    _commit_all(upstream, "원본 새 커밋")
    _git("add", "upstream", cwd=저장소)

    assert not [p for p in pack_check.source_gate_problems(저장소) if "기록과 다른 커밋" in p]


# ── .NET SDK 찾기 ──────────────────────────────────────────────────────────


def test_스쿠프에_있으면_그것을_쓴다(tmp_path, monkeypatch):
    """개발 머신의 자리다. PATH의 dotnet은 런타임뿐이라 SDK에 안 닿는다."""
    sdk = tmp_path / "apps" / "dotnet-sdk" / "current" / "dotnet.exe"
    sdk.parent.mkdir(parents=True)
    sdk.write_text("", encoding="utf-8")
    monkeypatch.setenv("SCOOP", str(tmp_path))
    monkeypatch.setattr(
        pack_check.subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a[0], 0, "10.0.302 [C:\\sdk]\n", ""),
    )

    assert pack_check.dotnet_path() == sdk


def test_스쿠프의_것이_SDK가_아니면_PATH를_본다(tmp_path, monkeypatch):
    """있다는 것만으로 고르면 같은 사고가 반대 방향으로 난다.

    깨진 설치나 SDK 없는 잔재가 스쿠프 자리에 남아 있으면, 존재만 보고 고른
    뒤 빌드에서 죽는다. PATH에 멀쩡한 것이 있는데도 그렇다.
    """
    sdk = tmp_path / "apps" / "dotnet-sdk" / "current" / "dotnet.exe"
    sdk.parent.mkdir(parents=True)
    sdk.write_text("", encoding="utf-8")
    monkeypatch.setenv("SCOOP", str(tmp_path))
    on_path = tmp_path / "dotnet.exe"
    on_path.write_text("", encoding="utf-8")
    monkeypatch.setattr(pack_check.shutil, "which", lambda name: str(on_path))

    def fake_run(args, **kwargs):
        # 스쿠프 것은 SDK를 하나도 안 낸다. PATH의 것만 낸다.
        listed = "" if args[0] == str(sdk) else "10.0.302 [C:\\sdk]\n"
        return subprocess.CompletedProcess(args, 0, listed, "")

    monkeypatch.setattr(pack_check.subprocess, "run", fake_run)

    assert pack_check.dotnet_path() == on_path


def test_스쿠프에_없으면_PATH의_SDK를_쓴다(tmp_path, monkeypatch):
    """러너의 자리다. `actions/setup-dotnet`이 깐 것은 PATH에 있고 SDK다.

    경로를 이 머신 사정으로 못 박아 두면 발행이 러너에서 돌 수가 없다 -
    2026-09-04에 첫 CI 발행이 정확히 그것으로 죽었다(runneradmin의 scoop을
    찾았다). **SDK인지 짐작하지 않고 `--list-sdks`로 묻는다.**
    """
    monkeypatch.setenv("SCOOP", str(tmp_path / "없다"))
    found = tmp_path / "dotnet.exe"
    found.write_text("", encoding="utf-8")
    monkeypatch.setattr(pack_check.shutil, "which", lambda name: str(found))
    monkeypatch.setattr(
        pack_check.subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a[0], 0, "10.0.302 [C:/sdk]\n", ""),
    )

    assert pack_check.dotnet_path() == found


def test_PATH의_dotnet이_런타임뿐이면_안_쓴다(tmp_path, monkeypatch):
    """SDK가 없으면 `--list-sdks`가 아무것도 안 낸다. 그때는 스쿠프 자리를 돌려준다.

    없는 경로를 돌려주는 것이 맞다 - 부르는 쪽이 그 이름을 대고 멈춘다.
    """
    scoop = tmp_path / "scoop"
    monkeypatch.setenv("SCOOP", str(scoop))
    found = tmp_path / "dotnet.exe"
    found.write_text("", encoding="utf-8")
    monkeypatch.setattr(pack_check.shutil, "which", lambda name: str(found))
    monkeypatch.setattr(
        pack_check.subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a[0], 0, "", ""),
    )

    assert pack_check.dotnet_path() == scoop / "apps" / "dotnet-sdk" / "current" / "dotnet.exe"


def test_요구하는_달라무드_버전은_설치_프로그램_상수에서_읽는다():
    # 검사가 따로 숫자를 들고 있으면 설치 프로그램과 갈라져도 아무도 모른다.
    assert pack_check.required_hook_version(REPO) == "15.0.4.2"


def _bundled(root, *, hook=True, now="15.0.3.7", backup="15.0.3.5"):
    if hook:
        folder = root / "addon" / "Hooks" / "15.0.3.7"
        folder.mkdir(parents=True)
        (folder / "Dalamud.KR.Compatibility.Patch.json").write_text("{}", encoding="utf-8")
    settings = root / "settings.json"
    settings.write_text(json.dumps({"HookVersion": now, "AutoStart": True}), encoding="utf-8")
    if backup is not None:
        (root / "settings.json.bak-installer").write_text(
            json.dumps({"HookVersion": backup, "AutoStart": True}), encoding="utf-8"
        )
    return settings


def test_한_벌이_놓이고_업데이터가_그_버전을_가리키면_지난다(tmp_path):
    settings = _bundled(tmp_path)
    assert pack_check.bundle_problems(tmp_path, settings, "15.0.3.7") == []


def test_요구_버전_후크가_없으면_잡는다(tmp_path):
    settings = _bundled(tmp_path, hook=False)
    assert any("15.0.3.7" in p for p in pack_check.bundle_problems(tmp_path, settings, "15.0.3.7"))


def test_업데이터가_옛_버전을_가리키면_잡는다(tmp_path):
    # 폴더만 놓이고 설정이 그대로면 게임에는 옛 달라무드가 붙는다(2026-10-18 실측).
    settings = _bundled(tmp_path, now="15.0.3.5")
    found = pack_check.bundle_problems(tmp_path, settings, "15.0.3.7")
    assert any("HookVersion" in p for p in found)


def test_백업이_없으면_잡는다(tmp_path):
    # 남의 설정에 쓰는 유일한 자리라 되돌릴 길이 남아야 한다.
    settings = _bundled(tmp_path, backup=None)
    assert any("백업" in p for p in pack_check.bundle_problems(tmp_path, settings, "15.0.3.7"))


def _updater_root(root, *, marker=None, backup=True):
    target = root / "versions" / "updater-v0.5.6-4f6ebd1d"
    target.mkdir(parents=True)
    (target / "Dalamud.Updater.Gui.exe").write_bytes(b"ours")
    (target / ".ready").write_text("sha256:x", encoding="utf-8")
    if marker is not None:
        (target / ".kr-override").write_text(marker, encoding="utf-8")
    if backup:
        (target / ".kr-original").mkdir()
        (target / ".kr-original" / "Dalamud.Updater.Gui.exe").write_bytes(b"official")
    return root


def test_업데이터_창이_우리_빌드로_바뀌었으면_지난다(tmp_path):
    root = _updater_root(tmp_path, marker="0.5.6.9524")
    assert pack_check.updater_override_problems(root, "0.5.6.9524") == []


def test_업데이터_창을_안_바꿨으면_잡는다(tmp_path):
    # 공식 0.5.6 창은 한섭 2026.11.25용 후크를 거부해 1초마다 검증 실패 창을 띄운다.
    root = _updater_root(tmp_path, marker=None)
    assert any("0.5.6.9524" in p for p in pack_check.updater_override_problems(root, "0.5.6.9524"))


def test_원본을_백업하지_않았으면_잡는다(tmp_path):
    root = _updater_root(tmp_path, marker="0.5.6.9524", backup=False)
    assert any("백업" in p for p in pack_check.updater_override_problems(root, "0.5.6.9524"))


def test_업데이터_창_빌드_번호는_설치_프로그램_상수에서_읽는다():
    assert pack_check.updater_override_version(REPO) == "0.5.6.9524"
