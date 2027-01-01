[CmdletBinding()]
param([string]$Executable, [switch]$Starter)
# Public MSAA client. Interact only through the Gallery or photo counter window created here.
$ErrorActionPreference = 'Stop'
if ($Starter -and !$Executable) { throw 'Supply the path to the built photo counter with -Executable.' }
if (!$Executable) { $Executable = Join-Path $PSScriptRoot '..\..\build\gallery.exe' }
$exe = (Get-Item -LiteralPath $Executable).FullName
if (!('SaltyPickerProbe' -as [type])) {
    Add-Type -AssemblyName Accessibility
    $options = @{}
    if ($PSVersionTable.PSEdition -eq 'Core') { $options.CompilerOptions = '/nowarn:1701' }
    Add-Type @options -ReferencedAssemblies ([Accessibility.IAccessible].Assembly.Location) -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using Accessibility;
public static class SaltyPickerProbe {
    [DllImport("user32.dll", CharSet=CharSet.Unicode)]
    static extern IntPtr FindWindowExW(IntPtr parent, IntPtr after, string cls, string title);
    [DllImport("user32.dll")]
    static extern uint GetWindowThreadProcessId(IntPtr window, out uint process);
    [DllImport("user32.dll")]
    static extern bool ShowWindowAsync(IntPtr window, int how);
    [DllImport("user32.dll")]
    public static extern bool PostMessageW(IntPtr window, int msg, IntPtr key, IntPtr data);
    [DllImport("oleacc.dll")]
    static extern int AccessibleObjectFromWindow(IntPtr window, uint objectId, ref Guid iid,
        [MarshalAs(UnmanagedType.Interface)] out IAccessible provider);

    public static IntPtr Open(uint pid) {
        IntPtr h = IntPtr.Zero;
        while ((h = FindWindowExW(IntPtr.Zero, h, "SaltyUI.Window", null)) != IntPtr.Zero) {
            uint owner;
            GetWindowThreadProcessId(h, out owner);
            if (owner == pid) { ShowWindowAsync(h, 5); return h; }
        }
        return IntPtr.Zero;
    }

    public static IAccessible Client(IntPtr h) {
        Guid iid = typeof(IAccessible).GUID;
        IAccessible client;
        int hr = AccessibleObjectFromWindow(h, 0xfffffffc, ref iid, out client);
        return hr == 0 && client != null && client.accChildCount > 0 ? client : null;
    }

    static int Child(IAccessible client, int role, string name, int state) {
        int count = client.accChildCount;
        for (int i = 1; i <= count; ++i) {
            if ((int)client.get_accRole(i) == role && client.get_accName(i) == name &&
                (((int)client.get_accState(i) & state) == state)) return i;
        }
        return 0;
    }

    public static bool StarterStep(object obj, int step) {
        var client = (IAccessible)obj;
        int id = 0;
        switch (step) {
            case 0: id = Child(client, 43, "Count 0, add one", 0); break;
            case 1:
                if (Child(client,43,"Count 1, add one",0)==0) return false;
                id = Child(client,46,"Photo",0x400);
                if (id == 0 || client.get_accValue(id) != "Alpine lake") return false;
                break;
            case 2:
                if (Child(client,42,"Find a photo",0)==0) return false;
                id = Child(client,34,"Coastal path",0); break;
            case 3:
                id = Child(client,46,"Photo",0x400);
                return id > 0 && client.get_accValue(id) == "Coastal path" &&
                       Child(client,43,"Count 1, add one",0)>0;
        }
        if (id == 0) return false;
        client.accDoDefaultAction(id);
        return true;
    }

    public static bool Trigger(object obj) {
        var client = (IAccessible)obj;
        int trigger = Child(client, 43, "Find a component", 0x400);
        if (trigger == 0) return false;
        client.accDoDefaultAction(trigger);
        return true;
    }

    public static bool Check(object obj, bool selected) {
        var client = (IAccessible)obj;
        if (Child(client, 33, "Find a component", 0x200) == 0) return false;
        int editor = Child(client, 42, "Find a component", 0);
        int row = Child(client, 34, "Slider", 0);
        int disabled = Child(client, 34, "Export (disabled)", 1);
        if (editor == 0 || row == 0 || disabled == 0 || client.accChildCount != 8)
            throw new Exception("Expected the editor, list and six choices as the only children.");
        if (!String.IsNullOrEmpty(client.get_accDefaultAction(disabled)))
            throw new Exception("Disabled choice exposes an action.");
        if ((((int)client.get_accState(row) & 2) != 0) != selected)
            throw new Exception("Unexpected Slider selection.");
        if (String.IsNullOrEmpty(client.get_accDefaultAction(row)))
            throw new Exception("Enabled choice has no action.");
        if (!selected) client.accDoDefaultAction(row);
        return true;
    }
}
'@
}

$process = Start-Process -FilePath $exe -PassThru -WindowStyle Hidden
$hwnd = [IntPtr]::Zero
$client = $null
try {
    $deadline = [DateTime]::UtcNow.AddSeconds(10)
    while ([DateTime]::UtcNow -lt $deadline -and !$process.HasExited) {
        $hwnd = [SaltyPickerProbe]::Open($process.Id)
        if ($hwnd -ne [IntPtr]::Zero) { break }
        Start-Sleep -Milliseconds 20
    }
    if ($hwnd -eq [IntPtr]::Zero) { throw 'Could not find the test window.' }
    while ([DateTime]::UtcNow -lt $deadline -and !$process.HasExited) {
        $client = [SaltyPickerProbe]::Client($hwnd)
        if ($null -ne $client) { break }
        Start-Sleep -Milliseconds 20
    }
    if ($null -eq $client) { throw 'The client did not expose MSAA.' }
    if ($Starter) {
        foreach ($step in 0..3) {
            $deadline = [DateTime]::UtcNow.AddSeconds(4)
            while (![SaltyPickerProbe]::StarterStep($client, $step)) {
                if ([DateTime]::UtcNow -gt $deadline) { throw "Starter failed at step $step" }
                Start-Sleep -Milliseconds 20
            }
        }
    } else {
        foreach ($selected in $false, $true) {
            $deadline = [DateTime]::UtcNow.AddSeconds(5)
            while (![SaltyPickerProbe]::Trigger($client)) {
                if ([DateTime]::UtcNow -gt $deadline) { throw 'Expected a collapsed component picker.' }
                Start-Sleep -Milliseconds 20
            }
            while (![SaltyPickerProbe]::Check($client, $selected)) {
                if ([DateTime]::UtcNow -gt $deadline) { throw 'Picker did not expand.' }
                Start-Sleep -Milliseconds 20
            }
        }
    }
    [void][SaltyPickerProbe]::PostMessageW($hwnd, 0x10, [IntPtr]::Zero, [IntPtr]::Zero)
    if (!$process.WaitForExit(5000) -or $process.ExitCode) { throw 'Client did not close cleanly.' }
    if ($Starter) {
        Write-Host 'MSAA count activation, opening and choosing Coastal path, count preservation and shutdown passed.'
    } else {
        Write-Host 'MSAA picker expansion, child roles, disabled action, selection and reopening passed.'
    }
} finally {
    if ($null -ne $client) { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($client) }
    if (!$process.HasExited) {
        [void]$process.CloseMainWindow()
        if (!$process.WaitForExit(2000)) { $process.Kill() }
    }
    $process.Dispose()
}
