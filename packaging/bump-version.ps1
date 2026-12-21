# Set a new version everywhere it is recorded, ready for a release tag.
# PowerShell port of bump-version.sh (same files, same edits).
#
# Usage: packaging\bump-version.ps1 0.3.0 "changelog line"
#
# Updates pyproject.toml, fcwm/__init__.py, packaging/arch/PKGBUILD (pkgrel back to 1),
# the default version and a %changelog entry in packaging/rpm/fcwm.spec and a packaging/debian/changelog entry.
# Pushing the tag v<version> then builds and publishes the release (.github/workflows/release.yml).
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)][string]$Version,
    [Parameter(Position = 1)][string]$Note
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$new = $Version
if ($new -notmatch '^\d+\.\d+\.\d+$') {
    Write-Error "usage: bump-version.ps1 X.Y.Z [changelog line]"
    exit 1
}
if (-not $Note) { $Note = "New upstream version $new." }

$top = Split-Path -Parent $PSScriptRoot
$utf8 = New-Object System.Text.UTF8Encoding $false
$inv = [System.Globalization.CultureInfo]::InvariantCulture

function Read-Repo([string]$path) {
    [System.IO.File]::ReadAllText((Join-Path $top $path))
}

function Write-Repo([string]$path, [string]$text) {
    [System.IO.File]::WriteAllText((Join-Path $top $path), $text, $utf8)
}

# The checkout may use CRLF (core.autocrlf); keep each file's own line ending.
function Get-Newline([string]$text) {
    if ($text.Contains("`r`n")) { return "`r`n" }
    return "`n"
}

function Replace-Once([string]$text, [string]$pattern, [string]$replacement) {
    [regex]::Replace($text, $pattern, { param($m) $replacement }, 'Multiline', [TimeSpan]::FromSeconds(5))
}

# -- current version -----------------------------------------------------------------
$pyproject = Read-Repo 'pyproject.toml'
$m = [regex]::Match($pyproject, '(?m)^version *= *"([^"]*)"')
if (-not $m.Success) { throw "no version in pyproject.toml" }
$old = $m.Groups[1].Value
if ($new -eq $old) { throw "already at $new" }

# -- pyproject.toml ------------------------------------------------------------------
$pyproject = Replace-Once $pyproject '(?m)^version *= *"[^"]*"' "version = `"$new`""
Write-Repo 'pyproject.toml' $pyproject

# -- fcwm/__init__.py ----------------------------------------------------------------
$init = Read-Repo 'fcwm/__init__.py'
$init = Replace-Once $init '(?m)^__version__ = ".*"' "__version__ = `"$new`""
Write-Repo 'fcwm/__init__.py' $init

# -- Arch PKGBUILD -------------------------------------------------------------------
$pkgbuild = Read-Repo 'packaging/arch/PKGBUILD'
$pkgbuild = Replace-Once $pkgbuild '(?m)^pkgver=.*' "pkgver=$new"
$pkgbuild = Replace-Once $pkgbuild '(?m)^pkgrel=.*' 'pkgrel=1'
Write-Repo 'packaging/arch/PKGBUILD' $pkgbuild

# -- RPM spec ------------------------------------------------------------------------
$spec = Read-Repo 'packaging/rpm/fcwm.spec'
$spec = Replace-Once $spec '%global fcwm_version [^}]*\}' "%global fcwm_version $new}"
$nl = Get-Newline $spec
$date = (Get-Date).ToString('ddd MMM dd yyyy', $inv)
$entry = "* $date Jan-Frederic Schubert <jfschubert@gmail.com> - $new-1$nl- $Note$nl$nl"
$marker = "%changelog$nl"
$at = $spec.IndexOf($marker)
if ($at -lt 0) { throw "no %changelog in fcwm.spec" }
$spec = $spec.Insert($at + $marker.Length, $entry)
Write-Repo 'packaging/rpm/fcwm.spec' $spec

# -- Debian changelog ----------------------------------------------------------------
$deb = Read-Repo 'packaging/debian/changelog'
$nl = Get-Newline $deb
# same format as `date -R`, e.g. "Fri, 09 Oct 2026 12:00:00 +0200"
$now = [DateTimeOffset]::Now
$off = $now.Offset
$offText = '{0}{1:00}{2:00}' -f $(if ($off -lt [TimeSpan]::Zero) { '-' } else { '+' }), [math]::Abs($off.Hours), [math]::Abs($off.Minutes)
$dateR = $now.ToString('ddd, dd MMM yyyy HH:mm:ss', $inv) + ' ' + $offText
$header = "fcwm ($new) unstable; urgency=medium$nl$nl  * $Note$nl$nl -- Jan-Frederic Schubert <jfschubert@gmail.com>  $dateR$nl$nl"
Write-Repo 'packaging/debian/changelog' ($header + $deb)

# -- report ----------------------------------------------------------------------------
Write-Host "==> $old -> $new"
Push-Location $top
try { git --no-pager diff --stat } catch { }
Pop-Location

Write-Host @"

Next steps:
  git commit -am "Release $new"
  git tag v$new
  git push; git push origin v$new      # GitHub Actions builds and publishes the release
"@
