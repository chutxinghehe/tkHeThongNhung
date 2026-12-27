# Real live serial terminal, with native screenshots of this application's window.
# Does not render a saved transcript into a fabricated terminal screenshot.
param([string]$Port='COM3')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$out=Join-Path $root 'results/board/screenshots'
New-Item -ItemType Directory -Force $out | Out-Null
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class MinmaxWindowCapture {
 [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}
'@
[MinmaxWindowCapture]::SetProcessDPIAware() | Out-Null
[System.Windows.Forms.Application]::EnableVisualStyles()
$form=New-Object System.Windows.Forms.Form
$form.Text="MINMAX_IP - LIVE UART - $Port - Arty A7-35T"
$form.StartPosition='Manual';$form.Location=New-Object Drawing.Point(75,30)
$form.Size=New-Object Drawing.Size(1320,790)
$form.BackColor=[Drawing.Color]::FromArgb(20,30,45)
$form.FormBorderStyle='FixedSingle';$form.MaximizeBox=$false
$heading=New-Object System.Windows.Forms.Label
$heading.Dock='Top';$heading.Height=60
$heading.Padding=New-Object Windows.Forms.Padding(12,7,0,0)
$heading.Font=New-Object Drawing.Font('Segoe UI',11)
$heading.ForeColor=[Drawing.Color]::White
$heading.Text="REAL UART | $Port | 115200 baud | 8N1 | no flow control`r`nDigilent Arty JTAG serial: 210319A27924A"
$console=New-Object System.Windows.Forms.TextBox
$console.Multiline=$true;$console.ReadOnly=$true;$console.WordWrap=$false
$console.ScrollBars='Both';$console.Dock='Fill'
$console.Font=New-Object Drawing.Font('Consolas',11)
$console.BackColor=[Drawing.Color]::FromArgb(10,16,25)
$console.ForeColor=[Drawing.Color]::FromArgb(196,234,214)
$console.BorderStyle='None'
$footer=New-Object Windows.Forms.Label
$footer.Dock='Bottom';$footer.Height=28;$footer.ForeColor=[Drawing.Color]::White
$footer.Padding=New-Object Windows.Forms.Padding(10,5,0,0)
$form.Controls.Add($console);$form.Controls.Add($footer);$form.Controls.Add($heading)
$serial=New-Object IO.Ports.SerialPort $Port,115200,([IO.Ports.Parity]::None),8,([IO.Ports.StopBits]::One)
$serial.Handshake='None';$serial.DtrEnable=$false;$serial.RtsEnable=$false
$serial.ReadTimeout=100;$serial.WriteTimeout=1000
$serial.Open()
$raw=New-Object IO.StreamWriter (Join-Path $out 'live_uart_raw.log'),$false,([Text.UTF8Encoding]::new($false))
$events=New-Object IO.StreamWriter (Join-Path $out 'capture_events.jsonl'),$false,([Text.UTF8Encoding]::new($false))
$phases=@(
 @{Name='board_example';Title='Required example: 10,20,5,8,30';Commands=@('help','clear','add 10','add 20','add 5','add 8','add 30','show')},
 @{Name='board_selftest';Title='MicroBlaze hardware self-test';Commands=@('test','show','test','show','test','show')},
 @{Name='board_sum64';Title='Unsigned uint32 input and SUM larger than 32 bits';Commands=@('clear','add 0xFFFFFFFF','add 0xFFFFFFFF','show','add -1','add 4294967296','show')}
)
$script:phase=0;$script:index=0;$script:waiting=$false;$script:received=''
$script:lastAction=[DateTime]::UtcNow;$script:finished=$false;$script:failure=$null
$timer=New-Object Windows.Forms.Timer;$timer.Interval=25
function Save-NativeScreenshot([string]$name){
 $timer.Stop()
 $form.Activate();[MinmaxWindowCapture]::SetForegroundWindow($form.Handle) | Out-Null
 $console.Refresh();$console.Update();$form.Refresh();$form.Update()
 [Windows.Forms.Application]::DoEvents();Start-Sleep -Milliseconds 300
 $bmp=New-Object Drawing.Bitmap $form.Width,$form.Height
 $form.DrawToBitmap($bmp,[Drawing.Rectangle]::new(0,0,$form.Width,$form.Height))
 $bmp.Save((Join-Path $out "$name.png"),[Drawing.Imaging.ImageFormat]::Png);$bmp.Dispose()
 $console.Text | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $out "$name.txt")
 $events.WriteLine((@{at=[DateTimeOffset]::Now.ToString('o');kind='native_window_screenshot';file="$name.png";source='System.Windows.Forms.Control.DrawToBitmap';window_title=$form.Text;port=$Port}|ConvertTo-Json -Compress));$events.Flush()
 $timer.Start()
}
$timer.Add_Tick({
 try{
  if($serial.BytesToRead -gt 0){
   $chunk=$serial.ReadExisting();$raw.Write($chunk);$raw.Flush()
   $console.AppendText($chunk);$script:received+=$chunk
   $events.WriteLine((@{at=[DateTimeOffset]::Now.ToString('o');kind='rx';text=$chunk}|ConvertTo-Json -Compress));$events.Flush()
  }
  $elapsed=([DateTime]::UtcNow-$script:lastAction).TotalMilliseconds
  if($script:waiting){
   if($script:received.EndsWith('> ') -and $elapsed -gt 180){$script:waiting=$false}
   elseif($elapsed -gt 30000){throw 'UART response timeout in live terminal'}
   else{return}
  }
  if($script:index -ge $phases[$script:phase].Commands.Count){
   Save-NativeScreenshot $phases[$script:phase].Name
   $script:phase++;$script:index=0
   if($script:phase -ge $phases.Count){$script:finished=$true;$timer.Stop();$form.Close();return}
   $console.Clear()
  }
  $footer.Text=$phases[$script:phase].Title+' | Capturing actual received serial bytes'
  $line=$phases[$script:phase].Commands[$script:index]
  $script:index++;$script:received='';$script:waiting=$true;$script:lastAction=[DateTime]::UtcNow
  $events.WriteLine((@{at=[DateTimeOffset]::Now.ToString('o');kind='tx';command=$line}|ConvertTo-Json -Compress));$events.Flush()
  $serial.Write($line+"`r")
 }catch{$script:failure=$_.Exception.ToString();$timer.Stop();$form.Close()}
})
$form.Add_Shown({$timer.Start()})
try{[void]$form.ShowDialog()}finally{
 $timer.Stop();$timer.Dispose();$serial.Close();$serial.Dispose();$raw.Close();$events.Close();$form.Dispose()
}
if($script:failure){throw $script:failure}
if(-not $script:finished){throw 'Capture window closed before completion'}
Write-Output 'LIVE_UART_SCREENSHOTS_CAPTURED'
