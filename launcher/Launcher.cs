using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("RIFTGUARD")]
[assembly: AssemblyProduct("RIFTGUARD")]
[assembly: AssemblyDescription("Launches the offline RIFTGUARD game")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

internal static class Launcher
{
    private const string GameFile = "RIFTGUARD.html";

    [STAThread]
    private static int Main()
    {
        string game = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, GameFile);
        if (!File.Exists(game))
        {
            MessageBox.Show("Keep RIFTGUARD.exe and " + GameFile + " in the same folder.\n\nMissing file\n" + game,
                "RIFTGUARD", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 1;
        }
        // Resolve the local path as an escaped file URI, including spaces and #.
        string uri = new Uri(game, UriKind.Absolute).AbsoluteUri;
        Environment.SpecialFolder[] roots = {
            Environment.SpecialFolder.ProgramFilesX86,
            Environment.SpecialFolder.ProgramFiles,
            Environment.SpecialFolder.LocalApplicationData
        };
        foreach (Environment.SpecialFolder root in roots)
        {
            string path = Environment.GetFolderPath(root);
            if (String.IsNullOrEmpty(path)) continue;
            string edge = Path.Combine(path, @"Microsoft\Edge\Application\msedge.exe");
            if (!File.Exists(edge)) continue;
            try
            {
                var app = new ProcessStartInfo(edge, "--app=\"" + uri + "\"");
                app.UseShellExecute = false;
                Process.Start(app);
                return 0;
            }
            catch (System.ComponentModel.Win32Exception) { }
            catch (InvalidOperationException) { }
        }
        try
        {
            Process.Start(new ProcessStartInfo(game) { UseShellExecute = true });
            return 0;
        }
        catch (Exception ex)
        {
            MessageBox.Show("Open " + GameFile + " in your browser.\n\n" + ex.Message,
                "RIFTGUARD", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 2;
        }
    }
}
