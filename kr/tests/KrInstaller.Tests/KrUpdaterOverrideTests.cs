using FF14AccessibilityInstaller;

namespace KrInstaller.Tests;

public sealed class KrUpdaterOverrideTests : IDisposable
{
    private readonly string _root = Path.Combine(Path.GetTempPath(), "krupd_" + Guid.NewGuid());
    private string Versions => Path.Combine(_root, "versions");
    private string Target => Path.Combine(Versions, KrUpdaterOverride.TargetFolder);
    private string Source => Path.Combine(_root, "source");

    public KrUpdaterOverrideTests() => Directory.CreateDirectory(_root);

    public void Dispose()
    {
        try { Directory.Delete(_root, recursive: true); }
        catch (IOException) { }
    }

    private void MakeTarget(params string[] files)
    {
        Directory.CreateDirectory(Target);
        foreach (var f in files) File.WriteAllText(Path.Combine(Target, f), "official " + f);
        File.WriteAllText(Path.Combine(Target, ".ready"), "sha256:x");
    }

    private void MakeSource(params string[] files)
    {
        Directory.CreateDirectory(Source);
        foreach (var f in files) File.WriteAllText(Path.Combine(Source, f), "ours " + f);
    }

    [Fact]
    public void No_target_folder_means_the_updater_moved_on()
    {
        // A newer updater release unpacks into a folder with another name. The
        // replacement is for 0.5.6 only, so it must not follow the updater there.
        Directory.CreateDirectory(Path.Combine(Versions, "updater-v0.5.7-12345678"));

        Assert.Equal(KrUpdaterOverride.State.NoTarget, KrUpdaterOverride.Check(Versions));
    }

    [Fact]
    public void Target_without_marker_needs_the_copy()
    {
        MakeTarget("Dalamud.Updater.Gui.exe");

        Assert.Equal(KrUpdaterOverride.State.NeedsCopy, KrUpdaterOverride.Check(Versions));
    }

    [Fact]
    public void Target_with_our_marker_is_done()
    {
        MakeTarget("Dalamud.Updater.Gui.exe");
        File.WriteAllText(Path.Combine(Target, KrUpdaterOverride.MarkerName), KrUpdaterOverride.BuildVersion);

        Assert.Equal(KrUpdaterOverride.State.Applied, KrUpdaterOverride.Check(Versions));
    }

    [Fact]
    public void A_marker_from_another_build_needs_the_copy()
    {
        MakeTarget("Dalamud.Updater.Gui.exe");
        File.WriteAllText(Path.Combine(Target, KrUpdaterOverride.MarkerName), "0.5.6.1");

        Assert.Equal(KrUpdaterOverride.State.NeedsCopy, KrUpdaterOverride.Check(Versions));
    }

    [Fact]
    public void Copy_keeps_the_originals_once_and_leaves_the_ready_marker()
    {
        MakeTarget("Dalamud.Updater.Gui.exe", "KrDalamudUpdaterGui.dll");
        MakeSource("Dalamud.Updater.Gui.exe", "KrDalamudUpdaterGui.dll");

        KrUpdaterOverride.CopyOver(Source, Target);
        // A second run must not back up our own files over the originals.
        KrUpdaterOverride.CopyOver(Source, Target);

        Assert.Equal("ours KrDalamudUpdaterGui.dll", File.ReadAllText(Path.Combine(Target, "KrDalamudUpdaterGui.dll")));
        Assert.Equal("official KrDalamudUpdaterGui.dll",
            File.ReadAllText(Path.Combine(Target, KrUpdaterOverride.BackupFolder, "KrDalamudUpdaterGui.dll")));
        // The bootstrap only launches a folder whose .ready it wrote itself.
        Assert.Equal("sha256:x", File.ReadAllText(Path.Combine(Target, ".ready")));
        Assert.Equal(KrUpdaterOverride.State.Applied, KrUpdaterOverride.Check(Versions));
    }
}
