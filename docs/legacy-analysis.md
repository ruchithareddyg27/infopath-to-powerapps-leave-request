# Conversion report: LeaveRequest

*InfoPath form* - source `leave-request.xsn`

| Effort points | Complexity | Suggested wave | Convert | Remediate | Redesign | Escalate |
|---:|---|---:|---:|---:|---:|---:|
| 18 | Simple | 1 | 18 | 0 | 0 | 0 |

## Data

8 fields (2 required, 0 in repeating groups).

| Field | Type | Required | Repeating group |
|---|---|---|---|
| employeeName | requiredString | yes |  |
| requestedBy | string |  |  |
| manager | string |  |  |
| leaveType | requiredString | yes |  |
| startDate | date |  |  |
| endDate | date |  |  |
| halfDay | boolean |  |  |
| justification | string |  |  |

**Views:** Request

**Data connections:**

- LeaveTypes (sharepointListAdapter)
- Main submit (sharepointListAdapterRW, submit)

## Conversion plan

Sorted by disposition: items that need a decision or redesign come first.

| Disposition | Category | Legacy feature | Where | Modern target | Power Fx / detail |
|---|---|---|---|---|---|
| convert | control | Button | Request / SubmitButton | Button | Submit |
| convert | control | Text box | Request / employeeName | Text input |  |
| convert | control | Date picker | Request / endDate | Date picker |  |
| convert | control | Check box | Request / halfDay | Toggle / Check box |  |
| convert | control | Text box | Request / justification | Text input |  |
| convert | control | Drop-down list fed by a data connection | Request / leaveType | Combo box with Choices() or a lookup source |  |
| convert | control | Person/Group picker | Request / manager | Combo box on a Person column |  |
| convert | control | Date picker | Request / startDate | Date picker |  |
| convert | data connection | Data connection: SharePoint list (read) | LeaveTypes | SharePoint connector | siteUrl=https://contoso.sharepoint.com/sites/hr; sharePointListID={6F1A0C2E-1111-4A4B-9C9C-0F0E0D0C0B0A} |
| convert | data connection | Data connection: SharePoint list (read/write) | Main submit | SharePoint connector + SubmitForm/Patch | siteUrl=https://contoso.sharepoint.com/sites/hr; sharePointListID={B2C3D4E5-2222-4A4B-9C9C-0F0E0D0C0B0A} |
| convert | rule | Formatting rule: hide control | Request / justification | Visible property | `Visible: !(leaveType <> "Unpaid")` |
| convert | rule | Action rule: submit | SubmitButton / Submit and close | SubmitForm() / Patch() | Main submit |
| convert | rule | Action rule: show a message | SubmitButton / Submit and close | Notify() | Your leave request was submitted. |
| convert | rule | Action rule: close form | SubmitButton / Submit and close | Exit() or Navigate() back |  |
| convert | rule | Validation rule | employeeName - "Employee name is required." | Power Fx validation (form Valid / Notify) | `IsBlank(employeeName)` |
| convert | rule | Validation rule | endDate - "End date must be on or after the start date." | Power Fx validation (form Valid / Notify) | `endDate < startDate` |
| convert | rule | Validation rule | justification - "Keep the justification under 500 characters." | Power Fx validation (form Valid / Notify) | `Len(justification) > 500` |
| convert | rule | Action rule: set a field's value | ruleSet_1 / Default requester | UpdateContext / Set / Patch | `Set(requestedBy, User().FullName)` |

Counts by category: control 8, data connection 2, rule 8

## Build notes

- **Text box** -> Text input: Bind Default to ThisItem.<column>; use Mode = TextMode.MultiLine for multi-line text.
- **Person/Group picker** -> Combo box on a Person column: Items = Office365Users.SearchUser({searchTerm: Self.SearchText}) or the column's Choices().
- **Drop-down list fed by a data connection** -> Combo box with Choices() or a lookup source: Use Choices([@List].Column) or Filter() over the source list; check delegation if the list is large.
- **Date picker** -> Date picker: Watch time zones: SharePoint stores UTC; set the column's display format explicitly.
- **Check box** -> Toggle / Check box: Bind to a Yes/No column.
- **Formatting rule: hide control** -> Visible property: Hide when the condition is true, so Visible is its negation.
- **Button** -> Button: Move its rule actions into OnSelect.
- **Data connection: SharePoint list (read)** -> SharePoint connector: Add the list as a data source; mind the 500/2,000-row delegation limit.
- **Validation rule** -> Power Fx validation (form Valid / Notify): The formula is the error condition: when it is true, block submit and show the message next to the field.
- **Action rule: set a field's value** -> UpdateContext / Set / Patch: Prefer setting the control's Default or Update over imperative Set where possible.
- **Action rule: submit** -> SubmitForm() / Patch(): Handle OnSuccess and OnFailure.

---
Effort points are relative sizing (convert 1, remediate 3, redesign 5, escalate 8), not hours. Calibrate tiers against your team's delivered forms.
