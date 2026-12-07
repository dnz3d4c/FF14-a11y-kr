namespace FF14AccessibilityInstaller;

/// <summary>
/// Puts our rebuild of the KR Dalamud updater's window program over the one the
/// updater's bootstrap launches, for the window in which the Korean client is
/// ahead of the updater.
///
/// **Temporary, and pinned to one release.** On 2026-12-07 the Korean client
/// became 2026.11.25 while updater 0.5.6 knows 2026.11.03 only. 0.5.6 refuses any
/// hook that is not its own 2026.11.03 build, so a correct hook alone is not
/// enough - the program that injects it has to accept it too. Our rebuild is the
/// 0.5.6 source with the game version, the ClientStructs hashes and the embedded
/// Korean ClientStructs changed, nothing else (docs/decisions.md D-24).
///
/// Only the folder of that one release is touched. The bootstrap unpacks every
/// release into its own "updater-v&lt;tag&gt;-&lt;hash&gt;" folder, so the day the
/// updater ships a newer release the bootstrap starts that one and this
/// replacement stops mattering without anybody removing it.
///
/// The originals are kept next to it, once, so the folder can be put back by
/// hand. The bootstrap's own ".ready" is left alone: it only launches a folder
/// whose marker it wrote itself.
///
/// No dependency on the rest of the installer, so the tests compile this file
/// alone.
/// </summary>
internal static class KrUpdaterOverride
{
    /// <summary>The bootstrap's folder for updater 0.5.6 (tag plus the first eight
    /// hex digits of the payload's SHA-256), measured on the development machine.</summary>
    public const string TargetFolder = "updater-v0.5.6-4f6ebd1d";

    /// <summary>File version of our rebuild. The last field is the ClientStructs
    /// build it carries.</summary>
    public const string BuildVersion = "0.5.6.9524";

    /// <summary>Written into the target after the copy; holds <see cref="BuildVersion"/>.</summary>
    public const string MarkerName = ".kr-override";

    /// <summary>Where the replaced files go, inside the target.</summary>
    public const string BackupFolder = ".kr-original";

    /// <summary>Where the bundle's copy of the rebuild is kept in the profile.</summary>
    public const string SourceFolder = "kr-updater-gui";

    public enum State
    {
        /// <summary>The 0.5.6 folder is not there: never unpacked, or the updater moved on.</summary>
        NoTarget,

        /// <summary>The folder is there and still runs the official program.</summary>
        NeedsCopy,

        /// <summary>Our rebuild is already in place.</summary>
        Applied,
    }

    public static State Check(string versionsRoot)
    {
        var target = Path.Combine(versionsRoot, TargetFolder);
        if (!Directory.Exists(target)) return State.NoTarget;
        var marker = Path.Combine(target, MarkerName);
        try
        {
            return File.Exists(marker) && File.ReadAllText(marker).Trim() == BuildVersion
                ? State.Applied
                : State.NeedsCopy;
        }
        catch (Exception)
        {
            return State.NeedsCopy;
        }
    }

    /// <summary>
    /// Copies every file of <paramref name="source"/> into <paramref name="target"/>.
    /// A file about to be replaced is moved to <see cref="BackupFolder"/> first,
    /// unless a backup of that name already exists - a second run would otherwise
    /// back up our own file over the original. The marker goes last, so a copy that
    /// dies half way is retried next time.
    /// </summary>
    public static void CopyOver(string source, string target)
    {
        var backup = Path.Combine(target, BackupFolder);
        Directory.CreateDirectory(backup);
        foreach (var file in Directory.EnumerateFiles(source))
        {
            var name = Path.GetFileName(file);
            var destination = Path.Combine(target, name);
            var kept = Path.Combine(backup, name);
            if (File.Exists(destination) && !File.Exists(kept))
                File.Copy(destination, kept);
            File.Copy(file, destination, overwrite: true);
        }
        File.WriteAllText(Path.Combine(target, MarkerName), BuildVersion);
    }
}
