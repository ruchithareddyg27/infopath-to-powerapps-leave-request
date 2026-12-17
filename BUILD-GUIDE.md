# Build guide

How the InfoPath leave request and its SharePoint Designer 2010 approval workflow are rebuilt in Power Apps and
Power Automate. Each decision traces back to a row in the analyzer reports:
[form](docs/legacy-analysis.md), [workflow](docs/legacy-workflow-analysis.md).

## 0. Environment

1. Get a Microsoft 365 developer tenant (or any tenant where you can create sites), plus a Power Apps Developer Plan
   environment named **Leave - Dev**.
2. Create a SharePoint team site, e.g. `/sites/hr`.
3. Run `./scripts/Provision-Lists.ps1 -SiteUrl <site> -ClientId <app id>`. It creates **Leave Types**, **Leave
   Requests** and **Flow Log** from [`sharepoint/lists.json`](sharepoint/lists.json).
4. In Leave - Dev, create a solution **LeaveRequestModernization** (publisher prefix `crd`). Build everything
   below *inside the solution*, so the [ALM pipeline](https://github.com/ruchithareddyg27/power-platform-alm-pipeline)
   can move it.
5. In the solution, add environment variables `crd_SharePointSiteUrl` and `crd_LeaveRequestsList` (type: Data
   source). The app and flow read the site and list from these, never from hard-coded URLs.

## 1. Data mapping

| InfoPath field | Analyzer finding | SharePoint column | Notes |
|---|---|---|---|
| employeeName | Text box, required | Title (Employee name) | required in list and form |
| requestedBy | Set by rule on load: `get-UserName()` | RequestedBy (Person) | defaulted to the signed-in user |
| manager | ActiveX person picker | Manager (Person) | combo box over Office 365 Users |
| leaveType | Drop-down from a SharePoint list | LeaveType (Choice) | values from Leave Types |
| startDate / endDate | Date pickers | StartDate / EndDate (date only) | stored date-only to avoid time-zone shifts |
| halfDay | Check box | HalfDay (Yes/No) | |
| justification | Text box, hidden unless Unpaid | Justification (multi-line) | |
| *(submit to list)* | SharePoint list adapter (read/write) | the list itself | `SubmitForm` |
| *(new)* | n/a | Status, ApproverComments | replace the 2010 workflow's field updates |

## 2. Canvas app (Power Apps)

Screens: **Home** (my requests gallery), **Request** (edit form), **Details** (view form).

**Home: gallery Items (delegation-safe):**

```powerfx
SortByColumns(
    Filter('Leave Requests', RequestedBy.Email = User().Email),
    "StartDate", SortOrder.Descending
)
```

Check Studio for a delegation warning after binding. If one appears, filter on `Author` (Created By) instead.

**Request: form `frmRequest`, DataSource `'Leave Requests'`.** Card properties:

| Card / control | Property | Formula | Replaces |
|---|---|---|---|
| RequestedBy card | Default | `If(frmRequest.Mode = FormMode.New, {Claims: "i:0#.f\|membership\|" & Lower(User().Email), DisplayName: User().FullName, Email: User().Email, Department: "", JobTitle: "", Picture: ""}, ThisItem.RequestedBy)` | rule *Default requester* |
| Manager combo box | Items | `Office365Users.SearchUserV2({searchTerm: Self.SearchText, top: 15}).value` | ActiveX contact selector |
| Justification card | Visible | `dcvLeaveType.Selected.Value = "Unpaid"` | formatting rule *hide when leaveType != "Unpaid"* |
| EndDate card | error label Text | `If(dcvEnd.SelectedDate < dcvStart.SelectedDate, "End date must be on or after the start date.")` | validation `endDate < startDate` |
| Justification card | error label Text | `If(Len(dcvJustification.Text) > 500, "Keep the justification under 500 characters.")` | validation `Len(justification) > 500` |
| Status card | Visible | `false` (defaults to *Submitted*, set by the list) | |

(The vertical bar inside the Claims string is part of the formula. It is escaped here only for the Markdown table.)

**Submit button OnSelect** (replaces *Submit and close*: submit, then show a message, then close):

```powerfx
If(
    IsBlank(dcvEnd.SelectedDate) || dcvEnd.SelectedDate >= dcvStart.SelectedDate,
    SubmitForm(frmRequest),
    Notify("End date must be on or after the start date.", NotificationType.Error)
)
```

**frmRequest.OnSuccess:**

```powerfx
Notify("Your leave request was submitted.", NotificationType.Success);
Navigate(Home, ScreenTransition.None)
```

**frmRequest.OnFailure:** `Notify(frmRequest.Error, NotificationType.Error)`

Required-field checks (`IsBlank(employeeName)`) come from the list columns being required, so the form blocks submit
on its own.

## 3. Approval flow (Power Automate)

Cloud flow **Leave request approval**, in the solution, using connection references for SharePoint, Office 365
Outlook and Approvals. Trigger: **SharePoint - When an item is created** (Site: `crd_SharePointSiteUrl`, List:
`crd_LeaveRequestsList`).

```
Scope: Try
  ├─ Create item (Flow Log): "Validated"                       ← LogToHistoryListActivity
  ├─ Condition: StartDate or EndDate empty
  │    └─ yes: Update item Status=Rejected; Send email to RequestedBy; Terminate (Succeeded)   ← If / SetField / Email / Stop
  ├─ Start and wait for an approval (Approve/Reject - First to respond)
  │     Assigned to: Manager email; Item link: the item's link    ← CollectDataTask + WaitForActivity (redesign)
  ├─ Update item: Status = outcome, ApproverComments = response comments
  ├─ Condition: outcome = Approve
  │    └─ yes: Create item in Payroll Queue (via HR service connection reference)   ← ImpersonationSequence (escalated)
  │           Delay 1 day; Send email to payroll                                      ← DelayFor / Email
  └─ Send email (V2) to RequestedBy with the outcome
Scope: Catch   (Configure run after: Try has failed, has timed out)
  ├─ Update item: Status = Error
  ├─ Create item (Flow Log): error details + link to this run
  └─ Terminate: Failed
```

- **Retries:** every SharePoint and Outlook action uses an exponential retry policy (count 4, interval PT10S).
- **Run link for the log:**
  `concat('https://make.powerautomate.com/environments/', workflow()?['tags']?['environmentName'], '/flows/', workflow()?['name'], '/runs/', workflow()?['run']?['name'])`
- **Escalated item:** the 2010 workflow wrote to the payroll queue through an *impersonation step*. The new flow
  uses a dedicated connection reference owned by an HR service account. Who owns that account is a decision for
  the business owner, recorded in the README.
- **Long waits:** an approval waits up to 30 days (the flow run limit). Requests still pending after that are
  picked up by a scheduled reminder flow (planned).

## 4. Test

Run every case in [`testing/uat-matrix.csv`](testing/uat-matrix.csv) against the legacy form (if you have it)
and against the new app, then record the results. Each validation rule and formatting rule from the analysis has
at least one case; CI checks that.

## 5. Package

Export the solution through the ALM pipeline's **Export solution from dev** workflow. Screenshots of the app, the
flow run history and the test results go in `docs/screenshots/`.
