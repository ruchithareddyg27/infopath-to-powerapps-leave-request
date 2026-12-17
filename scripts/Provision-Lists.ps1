<#
.SYNOPSIS
    Creates the SharePoint lists in sharepoint/lists.json on a site. Safe to re-run: existing lists and columns are
    left alone.
.EXAMPLE
    ./scripts/Provision-Lists.ps1 -SiteUrl https://contoso.sharepoint.com/sites/hr -ClientId <entra-app-id>
.NOTES
    Requires PnP.PowerShell 2.x or later (Install-Module PnP.PowerShell) and an Entra app registration for
    interactive sign-in. Not yet run against a tenant; see README status.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $SiteUrl,
    [Parameter(Mandatory)] [string] $ClientId,
    [string] $SchemaPath = (Join-Path $PSScriptRoot '..' 'sharepoint' 'lists.json')
)

$ErrorActionPreference = 'Stop'
$schema = Get-Content -Raw -Path $SchemaPath | ConvertFrom-Json

Connect-PnPOnline -Url $SiteUrl -ClientId $ClientId -Interactive

foreach ($list in $schema.lists) {
    if (-not (Get-PnPList -Identity $list.title -ErrorAction SilentlyContinue)) {
        Write-Host "Creating list '$($list.title)'"
        New-PnPList -Title $list.title -Template GenericList -OnQuickLaunch | Out-Null
        Set-PnPList -Identity $list.title -Description $list.description -EnableVersioning $true | Out-Null
    }

    foreach ($col in $list.columns) {
        if ($col.internalName -eq 'Title') {
            # Every list already has Title: just rename it.
            Set-PnPField -List $list.title -Identity 'Title' -Values @{ Title = $col.displayName; Required = [bool]$col.required } | Out-Null
            continue
        }
        if (Get-PnPField -List $list.title -Identity $col.internalName -ErrorAction SilentlyContinue) {
            continue
        }
        $params = @{
            List             = $list.title
            DisplayName      = $col.displayName
            InternalName     = $col.internalName
            Type             = $col.type
            Required         = [bool]$col.required
            AddToDefaultView = $true
        }
        if ($col.type -eq 'Choice') { $params.Choices = [string[]]$col.choices }
        Write-Host "  + $($col.internalName) ($($col.type))"
        Add-PnPField @params | Out-Null
        if ($col.type -eq 'DateTime') {
            Set-PnPField -List $list.title -Identity $col.internalName -Values @{ DisplayFormat = 0 } | Out-Null  # date only
        }
        if ($col.PSObject.Properties.Name -contains 'default') {
            Set-PnPField -List $list.title -Identity $col.internalName -Values @{ DefaultValue = $col.default } | Out-Null
        }
    }

    if ($list.PSObject.Properties.Name -contains 'seed') {
        $existing = (Get-PnPListItem -List $list.title -Fields 'Title').FieldValues.Title
        foreach ($value in $list.seed) {
            if ($existing -notcontains $value) { Add-PnPListItem -List $list.title -Values @{ Title = $value } | Out-Null }
        }
    }
}

Write-Host 'Done.'
