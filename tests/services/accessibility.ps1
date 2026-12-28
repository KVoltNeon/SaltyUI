[CmdletBinding()]
param([string]$Executable)

# Exercise the public MSAA interface from another process. Only the new test
# window receives input. No system pointer, keyboard or clipboard changes.
$ErrorActionPreference = 'Stop'
if (!$Executable) { $Executable = Join-Path $PSScriptRoot '..\..\build\hello.exe' }
$exe = (Get-Item -LiteralPath $Executable).FullName
if (!('SaltyAccessibilityProbe' -as [type])) {
    Add-Type -AssemblyName Accessibility
    $options = @{}
    $references = @([Accessibility.IAccessible].Assembly.Location)
    if ($PSVersionTable.PSEdition -eq 'Core') {
        $options.CompilerOptions = '/nowarn:1701'
        $references += 'System.Threading.Thread.dll'
    }
    Add-Type @options -ReferencedAssemblies $references -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using Accessibility;

public static class SaltyAccessibilityProbe {
    [DllImport("user32.dll", CharSet=CharSet.Unicode)]
    static extern IntPtr FindWindowExW(IntPtr parent, IntPtr after, string cls, string title);
    [DllImport("user32.dll")]
    static extern uint GetWindowThreadProcessId(IntPtr window, out uint process);
    [DllImport("user32.dll")]
    public static extern bool ShowWindowAsync(IntPtr window, int how);
    [DllImport("user32.dll")]
    public static extern bool PostMessageW(IntPtr window, int message, IntPtr wParam, IntPtr lParam);
    [DllImport("oleacc.dll")]
    static extern int AccessibleObjectFromWindow(IntPtr window, uint objectId, ref Guid iid,
        [MarshalAs(UnmanagedType.Interface)] out IAccessible provider);
    delegate void Listener(IntPtr hook, uint evt, IntPtr h, int obj, int child, uint thread, uint time);
    [DllImport("user32.dll")]
    static extern IntPtr SetWinEventHook(uint first, uint last, IntPtr module, Listener callback,
        uint pid, uint thread, uint flags);
    [DllImport("user32.dll")]
    static extern bool UnhookWinEvent(IntPtr hook);
    [DllImport("user32.dll")]
    static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int width, int height, uint flags);
    [DllImport("user32.dll")]
    static extern bool PeekMessageW(IntPtr msg, IntPtr h, uint min, uint max, uint remove);
    [DllImport("user32.dll")]
    static extern IntPtr DispatchMessageW(IntPtr msg);

    // Out-of-context delivery needs a message pump on the registering thread.
    public static void VerifyResize(object obj, IntPtr h, uint pid, int width) {
        IAccessible client = (IAccessible)obj;
        int x, y, w, height;
        client.accLocation(out x, out y, out w, out height, 1);
        int oldX = x;
        bool moved = false;
        Listener callback = delegate(IntPtr hook, uint evt, IntPtr window, int objId, int child,
                                     uint thread, uint time) {
            if (window == h && objId == -4 && child == 1) moved = true;
        };
        IntPtr msg = Marshal.AllocHGlobal(128);
        IntPtr listener = SetWinEventHook(0x800B, 0x800B, IntPtr.Zero, callback, pid, 0, 0);
        try {
            if (listener == IntPtr.Zero || !SetWindowPos(h, IntPtr.Zero, 0, 0, width, 330, 0x16))
                throw new Exception("Could not start the process-scoped MSAA resize check.");
            DateTime deadline = DateTime.UtcNow.AddSeconds(3);
            while (!moved && DateTime.UtcNow < deadline) {
                while (PeekMessageW(msg, IntPtr.Zero, 0, 0, 1)) DispatchMessageW(msg);
                System.Threading.Thread.Sleep(5);
            }
            client.accLocation(out x, out y, out w, out height, 1);
            if (!moved || x == oldX) throw new Exception("Missing child location or WinEvent after resize.");
        } finally {
            if (listener != IntPtr.Zero) UnhookWinEvent(listener);
            GC.KeepAlive(callback);
            Marshal.FreeHGlobal(msg);
        }
    }

    public static IntPtr Find(uint pid) {
        IntPtr h = IntPtr.Zero;
        while ((h = FindWindowExW(IntPtr.Zero, h, "SaltyUI.Window", null)) != IntPtr.Zero) {
            uint owner;
            GetWindowThreadProcessId(h, out owner);
            if (owner == pid) return h;
        }
        return IntPtr.Zero;
    }

    public static IAccessible Client(IntPtr h) {
        Guid iid = typeof(IAccessible).GUID;
        IAccessible provider;
        int hr = AccessibleObjectFromWindow(h, 0xfffffffc, ref iid, out provider);
        if (hr != 0 || provider == null || provider.accChildCount != 1) return null;
        return provider;
    }

    public static bool Checked(object obj) {
        IAccessible client = (IAccessible)obj;
        return ((int)client.get_accState(1) & 16) != 0;
    }

    public static bool Focused(object obj) {
        IAccessible client = (IAccessible)obj;
        object focus = client.accFocus;
        return focus != null && (int)focus == 1 && (((int)client.get_accState(1) & 4) != 0);
    }

    public static void FocusChild(object obj) {
        IAccessible client = (IAccessible)obj;
        client.accSelect(1, 1);
    }

    public static void Verify(object obj) {
        IAccessible client = (IAccessible)obj;
        if (client.get_accName(1) != "Lights") throw new Exception("Unexpected accessible name.");
        if ((int)client.get_accRole(1) != 44) throw new Exception("The switch was not a checkbox.");
        if (Checked(client)) throw new Exception("Expected the initial unchecked state.");
        int x, y, w, h;
        client.accLocation(out x, out y, out w, out h, 1);
        if (w <= 0 || h <= 0 || (int)client.accHitTest(x + w / 2, y + h / 2) != 1)
            throw new Exception("Location and hit testing disagreed.");
        if (String.IsNullOrEmpty(client.get_accDefaultAction(1)))
            throw new Exception("The enabled control needs an action.");
        client.accDoDefaultAction(1);
    }
}
'@
}

$process = Start-Process -FilePath $exe -PassThru -WindowStyle Hidden
$handle = [IntPtr]::Zero
$client = $null
try {
    $deadline = [DateTime]::UtcNow.AddSeconds(10)
    while ([DateTime]::UtcNow -lt $deadline -and !$process.HasExited) {
        $handle = [SaltyAccessibilityProbe]::Find($process.Id)
        if ($handle -ne [IntPtr]::Zero) { break }
        Start-Sleep -Milliseconds 25
    }
    if ($handle -eq [IntPtr]::Zero) { throw 'The Lights test window did not open.' }
    [void][SaltyAccessibilityProbe]::ShowWindowAsync($handle, 5)
    while ([DateTime]::UtcNow -lt $deadline -and !$process.HasExited) {
        $client = [SaltyAccessibilityProbe]::Client($handle)
        if ($null -ne $client) { break }
        Start-Sleep -Milliseconds 25
    }
    if ($null -eq $client) { throw 'The MSAA client did not report one child.' }
    [SaltyAccessibilityProbe]::VerifyResize($client, $handle, $process.Id, 420)
    [SaltyAccessibilityProbe]::Verify($client)
    $deadline = [DateTime]::UtcNow.AddSeconds(5)
    while ([DateTime]::UtcNow -lt $deadline -and ![SaltyAccessibilityProbe]::Checked($client)) {
        Start-Sleep -Milliseconds 25
    }
    if (![SaltyAccessibilityProbe]::Checked($client)) { throw 'MSAA default action did not check the switch.' }
    # Move focus to child 1 via MSAA accSelect(SELFLAG_TAKEFOCUS), then toggle with Space without Tab.
    [SaltyAccessibilityProbe]::FocusChild($client)
    $deadline = [DateTime]::UtcNow.AddSeconds(3)
    while ([DateTime]::UtcNow -lt $deadline -and ![SaltyAccessibilityProbe]::Focused($client)) {
        Start-Sleep -Milliseconds 25
    }
    if (![SaltyAccessibilityProbe]::Focused($client)) { throw 'MSAA accSelect did not synchronize accFocus/STATE_SYSTEM_FOCUSED.' }
    [SaltyAccessibilityProbe]::VerifyResize($client, $handle, $process.Id, 520)
    [void][SaltyAccessibilityProbe]::PostMessageW($handle, 0x100, [IntPtr]32, [IntPtr]1)
    [void][SaltyAccessibilityProbe]::PostMessageW($handle, 0x101, [IntPtr]32, [IntPtr]1)
    $deadline = [DateTime]::UtcNow.AddSeconds(5)
    while ([DateTime]::UtcNow -lt $deadline -and [SaltyAccessibilityProbe]::Checked($client)) {
        Start-Sleep -Milliseconds 25
    }
    if ([SaltyAccessibilityProbe]::Checked($client)) { throw 'MSAA accSelect followed by Space did not uncheck the switch.' }
    # Verify Tab + Space toggles it back on.
    foreach ($key in 9, 32) {
        [void][SaltyAccessibilityProbe]::PostMessageW($handle, 0x100, [IntPtr]$key, [IntPtr]1)
        [void][SaltyAccessibilityProbe]::PostMessageW($handle, 0x101, [IntPtr]$key, [IntPtr]1)
    }
    $deadline = [DateTime]::UtcNow.AddSeconds(5)
    while ([DateTime]::UtcNow -lt $deadline -and ![SaltyAccessibilityProbe]::Checked($client)) {
        Start-Sleep -Milliseconds 25
    }
    if (![SaltyAccessibilityProbe]::Checked($client)) { throw 'Tab and Space did not re-check the switch.' }
    [void][SaltyAccessibilityProbe]::PostMessageW($handle, 0x10, [IntPtr]::Zero, [IntPtr]::Zero)
    if (!$process.WaitForExit(5000) -or $process.ExitCode -ne 0) { throw 'Lights did not close cleanly.' }
    Write-Host 'MSAA name, role, state, bounds, hit test, location events, accSelect focus, activation, keyboard toggle and clean exit passed.'
} finally {
    if ($null -ne $client) { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($client) }
    if (!$process.HasExited) {
        [void]$process.CloseMainWindow()
        if (!$process.WaitForExit(2000)) { $process.Kill() }
    }
    $process.Dispose()
}
