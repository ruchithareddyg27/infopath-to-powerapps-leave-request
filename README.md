# InfoPath to Power Apps: Leave Request Modernization

[![CI](https://github.com/ruchithareddyg27/infopath-to-powerapps-leave-request/actions/workflows/ci.yml/badge.svg)](https://github.com/ruchithareddyg27/infopath-to-powerapps-leave-request/actions/workflows/ci.yml)

> **Status: in progress.** The legacy analysis, SharePoint list design, provisioning script, app and flow design,
> and test matrix are done and checked in CI. The **canvas app and approval flow are being built** in a
> Microsoft 365 developer tenant. Test results and screenshots will be added once they are recorded. Nothing below
> claims results that haven't been run; every test case still reads *Not run*.

This project converts a leave request built on **InfoPath + a SharePoint Designer 2010 workflow** into a
**Power Apps canvas app on SharePoint Online lists**, with a **Power Automate approval flow**, packaged in a solution
for [ALM deployment](https://github.com/ruchithareddyg27/power-platform-alm-pipeline).

## Approach

1. **Analyze before building.** The legacy form and workflow were inventoried with
   [legacy-forms-workflow-analyzer](https://github.com/ruchithareddyg27/legacy-forms-workflow-analyzer):
   - [Form report](docs/legacy-analysis.md): 8 fields, 8 controls, 3 validation rules, 1 formatting rule, 2 data
     connections. Simple, wave 1.
   - [Workflow report](docs/legacy-workflow-analysis.md): 13 activities, including a *wait for field change*
     and a *collect data* task (redesign) and an impersonation step (escalate).
2. **Design the data.** [`sharepoint/lists.json`](sharepoint/lists.json) maps every InfoPath field to a list column
   and records its source. [`scripts/Provision-Lists.ps1`](scripts/Provision-Lists.ps1) (PnP PowerShell) creates the
   lists from that file, and is safe to re-run.
3. **Rebuild.** [BUILD-GUIDE.md](BUILD-GUIDE.md) has the screen design, the Power Fx for each rule (traced to the
   rule it replaces), and the approval flow with Try/Catch scopes, retries, a business-visible log and
   environment variables.
4. **Prove parity.** [`testing/uat-matrix.csv`](testing/uat-matrix.csv) has functional, workflow, security,
   regression and smoke cases. Each one is run against the legacy form and the new app.

## What CI checks

`tests/test_traceability.py` keeps the analysis, the design and the tests in sync:

- every InfoPath field has a SharePoint column of a compatible type, and required fields stay required
- the Choice values for leave type match the Leave Types lookup seed
- every validation and formatting rule from the analysis has a test case
- every redesigned or branching workflow step has a test case
- test results are only *Not run / Pass / Fail / N/A*

CI also syntax-checks the PowerShell provisioning script.

## Key conversion decisions

| Legacy | Modern | Why |
|---|---|---|
| Submit to SharePoint list (InfoPath) | `SubmitForm` on an edit form bound to the list | direct equivalent |
| ActiveX person picker | Combo box over `Office365Users.SearchUserV2` into a Person column | supported people picker |
| *Hide justification unless Unpaid* | `Visible: dcvLeaveType.Selected.Value = "Unpaid"` | rule translated by the analyzer |
| 2010 *Collect data* + *Wait for field change* | **Start and wait for an approval** | built-in approvals, no polling |
| Workflow history list | **Flow Log** list + run link | readable by the business, not only admins |
| Impersonation step (payroll write) | HR service-account connection reference | **decision pending** with the business owner |

## Roadmap

- [x] Legacy form and workflow analysis
- [x] List design, provisioning script, traceability tests
- [x] App and flow design with Power Fx and error handling
- [x] UAT matrix
- [ ] Provision lists in the developer tenant
- [ ] Build the canvas app and the approval flow in the solution
- [ ] Run UAT against both versions and record the results
- [ ] Export through the ALM pipeline; add screenshots

## Note on the legacy files

The InfoPath form and SharePoint Designer workflow analyzed here are the **synthetic samples** from the analyzer
repo. They model a typical leave request and don't come from any real organization.

## License

MIT
